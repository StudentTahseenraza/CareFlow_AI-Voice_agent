import { PipecatClient } from "@pipecat-ai/client-js";
import { SmallWebRTCTransport } from "@pipecat-ai/small-webrtc-transport";
import { useCallback, useEffect, useRef, useState } from "react";
import { useEvents } from "@/context/EventsContext";
import { formatDate, formatTime } from "@/lib/utils";
import { playConnected, playEnded, startRing } from "@/lib/sounds";
import { api } from "@/services/api";
import type { Appointment, CallState, ServerEvent, SessionState, TimelineItem } from "@/types";

export type Speaker = "user" | "bot" | "none";
export type Quality = "good" | "fair" | "poor" | "unknown";

const withTimeout = <T,>(p: Promise<T>, ms: number, msg: string) =>
  Promise.race([p, new Promise<T>((_, rej) => setTimeout(() => rej(new Error(msg)), ms))]);

/**
 * Owns the whole browser side of a call:
 *   mic -> Pipecat client (SmallWebRTC) -> server pipeline -> bot audio back.
 * Transcript, tool and booking events arrive over the dashboard WebSocket, tagged with this call's id.
 */
export function useVoiceCall() {
  const { subscribe } = useEvents();
  const [state, setStateRaw] = useState<CallState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [muted, setMuted] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [timeline, setTimeline] = useState<TimelineItem[]>([]);
  const [speaker, setSpeaker] = useState<Speaker>("none");
  const [quality, setQuality] = useState<Quality>("unknown");
  const [context, setContext] = useState<SessionState | null>(null);
  const [booking, setBooking] = useState<Appointment | null>(null);
  const [cancellation, setCancellation] = useState<Appointment | null>(null);

  const stateRef = useRef<CallState>("idle");
  const callIdRef = useRef<string | null>(null);
  const clientRef = useRef<PipecatClient | null>(null);
  const stopRing = useRef<(() => void) | null>(null);
  const audioCtx = useRef<AudioContext | null>(null);
  const micAn = useRef<AnalyserNode | null>(null);
  const botAn = useRef<AnalyserNode | null>(null);
  const botEl = useRef<HTMLAudioElement | null>(null);
  const speakerRef = useRef<Speaker>("none");
  const mutedRef = useRef(false);
  const startedAt = useRef(0);
  const freq = useRef(new Uint8Array(256));

  const setState = (s: CallState) => {
    stateRef.current = s;
    setStateRaw(s);
  };

  const push = useCallback((item: Omit<TimelineItem, "ts"> & { ts?: string }) => {
    setTimeline((t) => [...t, { ...item, ts: item.ts ?? new Date().toISOString() }]);
  }, []);

  /* ---------- audio analysis (real signal, not decoration) ---------- */
  const attach = useCallback((track: MediaStreamTrack, who: "mic" | "bot") => {
    const ac = (audioCtx.current ??= new AudioContext());
    void ac.resume();
    const stream = new MediaStream([track]);
    const an = ac.createAnalyser();
    an.fftSize = 512;
    an.smoothingTimeConstant = 0.75;
    ac.createMediaStreamSource(stream).connect(an);
    if (who === "bot") {
      botEl.current?.remove();
      const el = document.createElement("audio");
      el.autoplay = true;
      el.srcObject = stream; // also required for Chrome to feed remote WebRTC audio to the analyser
      void el.play().catch(() => undefined);
      botEl.current = el;
      botAn.current = an;
    } else {
      micAn.current = an;
    }
  }, []);

  useEffect(() => {
    if (state !== "connected") return;
    const buf = new Uint8Array(512);
    let lastBot = 0;
    let lastUser = 0;
    const rms = (an: AnalyserNode | null) => {
      if (!an) return 0;
      an.getByteTimeDomainData(buf);
      let sum = 0;
      for (let i = 0; i < buf.length; i++) {
        const x = (buf[i] - 128) / 128;
        sum += x * x;
      }
      return Math.sqrt(sum / buf.length);
    };
    const id = window.setInterval(() => {
      const now = Date.now();
      if (rms(botAn.current) > 0.012) lastBot = now;
      if (!mutedRef.current && rms(micAn.current) > 0.03) lastUser = now;
      const next: Speaker = now - lastBot < 350 ? "bot" : now - lastUser < 350 ? "user" : "none";
      if (next !== speakerRef.current) {
        speakerRef.current = next;
        setSpeaker(next);
      }
    }, 80);
    return () => window.clearInterval(id);
  }, [state]);

  /** Frequency bins of whoever is currently speaking, for the canvas waveform. */
  const getFrequencyData = useCallback((): { data: Uint8Array; who: Speaker } => {
    const who = speakerRef.current;
    const an = who === "bot" ? botAn.current : micAn.current;
    if (an && !(who === "user" && mutedRef.current)) an.getByteFrequencyData(freq.current);
    else freq.current.fill(0);
    return { data: freq.current, who };
  }, []);

  /* ---------- timer + connection quality ---------- */
  useEffect(() => {
    if (state !== "connected") return;
    const t = window.setInterval(() => setSeconds(Math.floor((Date.now() - startedAt.current) / 1000)), 500);
    const probe = async () => {
      const t0 = performance.now();
      try {
        await api.health();
        const ms = performance.now() - t0;
        setQuality(ms < 150 ? "good" : ms < 400 ? "fair" : "poor");
      } catch {
        setQuality("poor");
      }
    };
    void probe();
    const q = window.setInterval(probe, 5000);
    return () => {
      window.clearInterval(t);
      window.clearInterval(q);
    };
  }, [state]);

  /* ---------- server events for this call ---------- */
  useEffect(
    () =>
      subscribe((e: ServerEvent) => {
        if (!e.call_id || e.call_id !== callIdRef.current) return;
        switch (e.type) {
          case "transcript":
            push({ id: `${e.ts}-${e.role}`, kind: e.role === "user" ? "user" : "assistant", text: e.text, ts: e.ts });
            break;
          case "tool_call":
            push({ id: `tool-${e.tool_call_id}`, kind: "tool", text: e.label, status: "running", ts: e.ts });
            break;
          case "tool_result":
            setTimeline((t) =>
              t.map((i) =>
                i.id === `tool-${e.tool_call_id}`
                  ? { ...i, status: e.ok ? "ok" : "failed", detail: e.ok ? undefined : e.summary }
                  : i,
              ),
            );
            break;
          case "session_state":
            setContext(e.state);
            break;
          case "booking_created": {
            const a: Appointment = e.appointment;
            setBooking(a);
            push({
              id: `book-${a.id}`, kind: "booking", meta: a, ts: e.ts,
              text: `Appointment #${a.id} booked · ${a.doctor_name}, ${formatDate(a.appointment_date)} at ${formatTime(a.appointment_time)}`,
            });
            break;
          }
          case "appointment_cancelled": {
            const a: Appointment = e.appointment;
            setCancellation(a);
            push({
              id: `cancel-${a.id}-${e.ts}`, kind: "cancellation", meta: a, ts: e.ts,
              text: `Appointment #${a.id} cancelled · ${a.doctor_name}, ${formatDate(a.appointment_date)}`,
            });
            break;
          }
          case "call_error":
            setError(e.message);
            break;
          case "call_ended":
            if (stateRef.current === "connected" || stateRef.current === "connecting") finish(false);
            break;
        }
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [subscribe, push],
  );

  /* ---------- lifecycle ---------- */
  const teardownMedia = () => {
    stopRing.current?.();
    stopRing.current = null;
    botEl.current?.remove();
    botEl.current = null;
    micAn.current = botAn.current = null;
    speakerRef.current = "none";
    setSpeaker("none");
  };

  function finish(hadError: boolean) {
    if (stateRef.current === "ended") return;
    teardownMedia();
    void clientRef.current?.disconnect().catch(() => undefined);
    clientRef.current = null;
    setState(hadError ? "idle" : "ended");
    if (!hadError) playEnded();
  }

  const start = useCallback(async () => {
    if (stateRef.current !== "idle" && stateRef.current !== "ended") return;
    setError(null);
    setTimeline([]);
    setBooking(null);
    setCancellation(null);
    setContext(null);
    setSeconds(0);
    setMuted(false);
    mutedRef.current = false;
    setQuality("unknown");
    setState("connecting");
    stopRing.current = startRing();

    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error("This browser can't access the microphone. Use Chrome, Edge or Safari on localhost or HTTPS.");
      }
      try {
        const probe = await navigator.mediaDevices.getUserMedia({ audio: true });
        probe.getTracks().forEach((t) => t.stop());
      } catch {
        throw new Error("Microphone access is blocked. Allow the microphone for this site, then start the call again.");
      }

      const { call_id } = await api.voiceStart();
      callIdRef.current = call_id;

      const client = new PipecatClient({
        transport: new SmallWebRTCTransport(),
        enableMic: true,
        enableCam: false,
        callbacks: {
          onTrackStarted: (track: MediaStreamTrack, participant?: { local?: boolean }) => {
            if (track.kind !== "audio") return;
            attach(track, participant?.local ? "mic" : "bot");
          },
          onDisconnected: () => {
            if (stateRef.current === "connected") {
              setError("The connection to the voice agent was lost.");
              finish(false);
            }
          },
          onError: (msg: unknown) => {
            if (stateRef.current === "connecting") {
              const m = (msg as { data?: { message?: string } })?.data?.message;
              setError(m ?? "Could not reach the voice agent.");
            }
          },
        },
      });
      clientRef.current = client;

      await withTimeout(
        client.connect({ webrtcRequestParams: { endpoint: "/api/offer", requestData: { call_id } } } as any),
        25000,
        "The voice agent didn't answer in time. Check that the backend is running and your API keys are set.",
      );

      if (stateRef.current !== "connecting") return; // user hung up while connecting
      try {
        const local = (client as any).tracks?.()?.local?.audio as MediaStreamTrack | undefined;
        if (local && !micAn.current) attach(local, "mic");
      } catch { /* mic track arrives through onTrackStarted instead */ }

      stopRing.current?.();
      stopRing.current = null;
      startedAt.current = Date.now();
      setState("connected");
      playConnected();
    } catch (e) {
      teardownMedia();
      void clientRef.current?.disconnect().catch(() => undefined);
      clientRef.current = null;
      if (callIdRef.current) void api.voiceEnd(callIdRef.current).catch(() => undefined);
      setError(e instanceof Error ? e.message : "Could not start the call.");
      setState("idle");
    }
  }, [attach]);

  const end = useCallback(async () => {
    if (stateRef.current !== "connected" && stateRef.current !== "connecting") return;
    setState("ending");
    const id = callIdRef.current;
    if (id) await api.voiceEnd(id).catch(() => undefined);
    await new Promise((r) => setTimeout(r, 400));
    finish(false);
  }, []);

  const toggleMute = useCallback(() => {
    const next = !mutedRef.current;
    mutedRef.current = next;
    setMuted(next);
    clientRef.current?.enableMic(!next);
  }, []);

  const reset = useCallback(() => {
    if (stateRef.current === "ended") setState("idle");
  }, []);

  useEffect(
    () => () => {
      teardownMedia();
      void clientRef.current?.disconnect().catch(() => undefined);
      if (callIdRef.current && stateRef.current === "connected") void api.voiceEnd(callIdRef.current).catch(() => undefined);
    },
    [],
  );

  return {
    state, error, muted, seconds, timeline, speaker, quality, context, booking, cancellation,
    start, end, toggleMute, reset, getFrequencyData,
  };
}
