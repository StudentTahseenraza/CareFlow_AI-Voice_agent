import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { toast } from "sonner";
import type { Appointment, ServerEvent } from "@/types";
import { formatDate, formatTime } from "@/lib/utils";

type Listener = (e: ServerEvent) => void;
type Highlight = { kind: "booked" | "cancelled"; at: number };

interface EventsValue {
  connected: boolean;
  /** increments whenever data changed on the server; pages refetch on change */
  revision: number;
  highlights: Record<number, Highlight>;
  subscribe: (l: Listener) => () => void;
}

const Ctx = createContext<EventsValue | null>(null);
const HIGHLIGHT_MS = 12000;

export function EventsProvider({ children }: { children: ReactNode }) {
  const [connected, setConnected] = useState(false);
  const [revision, setRevision] = useState(0);
  const [highlights, setHighlights] = useState<Record<number, Highlight>>({});
  const listeners = useRef(new Set<Listener>());

  const subscribe = useCallback((l: Listener) => {
    listeners.current.add(l);
    return () => void listeners.current.delete(l);
  }, []);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let retry = 0;
    let timer: number | undefined;
    let ping: number | undefined;
    let closed = false;

    const open = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(`${proto}://${location.host}/ws/events`);
      ws.onopen = () => {
        retry = 0;
        setConnected(true);
        setRevision((r) => r + 1); // catch up on anything missed while offline
        ping = window.setInterval(() => ws?.readyState === 1 && ws.send("ping"), 20000);
      };
      ws.onmessage = (m) => {
        let e: ServerEvent;
        try {
          e = JSON.parse(m.data);
        } catch {
          return;
        }
        listeners.current.forEach((l) => l(e));
        if (e.type === "booking_created" || e.type === "appointment_cancelled") {
          const a: Appointment = e.appointment;
          const booked = e.type === "booking_created";
          setRevision((r) => r + 1);
          setHighlights((h) => ({ ...h, [a.id]: { kind: booked ? "booked" : "cancelled", at: Date.now() } }));
          window.setTimeout(() => setHighlights((h) => {
            const { [a.id]: _gone, ...rest } = h;
            return rest;
          }), HIGHLIGHT_MS);
          toast(booked ? "Appointment booked" : "Appointment cancelled", {
            description: `${a.doctor_name} · ${formatDate(a.appointment_date)}, ${formatTime(a.appointment_time)}`,
          });
        }
      };
      ws.onclose = () => {
        setConnected(false);
        window.clearInterval(ping);
        if (!closed) timer = window.setTimeout(open, Math.min(8000, 800 * 2 ** retry++));
      };
      ws.onerror = () => ws?.close();
    };
    open();
    return () => {
      closed = true;
      window.clearTimeout(timer);
      window.clearInterval(ping);
      ws?.close();
    };
  }, []);

  const value = useMemo(() => ({ connected, revision, highlights, subscribe }), [connected, revision, highlights, subscribe]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useEvents() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useEvents must be used inside EventsProvider");
  return v;
}
