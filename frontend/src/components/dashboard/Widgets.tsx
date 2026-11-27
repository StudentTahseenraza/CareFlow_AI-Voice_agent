import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { StatusPill } from "@/components/ui/status";
import { cn, formatDate, formatTime, timeAgo } from "@/lib/utils";
import type { Appointment, DashboardStats, Health } from "@/types";

const TOOLTIP = {
  contentStyle: { background: "#131b27", border: "1px solid #243145", borderRadius: 8, fontSize: 12, color: "#f1ede4" },
  cursor: { fill: "rgba(255,255,255,0.04)" },
  labelStyle: { color: "#8a97aa" },
};
const AXIS = { stroke: "#5a687c", fontSize: 11, tickLine: false, axisLine: false } as const;

export function StatStrip({ s }: { s: DashboardStats | null }) {
  const items: [string, number | undefined][] = [
    ["Doctors", s?.total_doctors],
    ["Open slots today", s?.available_slots_today],
    ["Appointments", s?.total_appointments],
    ["Confirmed", s?.confirmed],
    ["Cancelled", s?.cancelled],
    ["Booked for today", s?.today_appointments],
  ];
  return (
    <dl className="grid grid-cols-2 divide-ink-700 border-y border-ink-700 sm:grid-cols-3 lg:grid-cols-6 lg:divide-x [&>div]:border-ink-700 max-lg:[&>div]:border-b">
      {items.map(([label, value], i) => (
        <div key={label} className={cn("px-0 py-5 lg:px-5", i === 0 && "lg:pl-0")}>
          <dt className="text-xs text-mute">{label}</dt>
          <dd className="mt-1.5 text-2xl font-semibold tabular-nums">{value ?? <span className="text-faint">–</span>}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Panel({ title, note, children, className }: { title: string; note?: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={cn("rounded-xl border border-ink-700 bg-ink-900 p-5 shadow-panel", className)}>
      <div className="mb-4">
        <h2 className="text-sm font-semibold">{title}</h2>
        {note && <p className="mt-0.5 text-xs text-mute">{note}</p>}
      </div>
      {children}
    </section>
  );
}

function Empty({ children }: { children: React.ReactNode }) {
  return <div className="grid h-[180px] place-items-center text-center text-sm text-faint">{children}</div>;
}

export function TodayChart({ s }: { s: DashboardStats | null }) {
  const data = s?.today_by_hour ?? [];
  return (
    <Panel title="Today’s slots by hour" note="Booked against still open, across all doctors">
      {data.length === 0 ? (
        <Empty>No clinic hours scheduled today.</Empty>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={data} barCategoryGap={14}>
            <CartesianGrid vertical={false} stroke="#1a2433" />
            <XAxis dataKey="hour" {...AXIS} />
            <YAxis {...AXIS} allowDecimals={false} width={24} />
            <Tooltip {...TOOLTIP} />
            <Bar dataKey="booked" name="Booked" stackId="a" fill="#46d6b8" />
            <Bar dataKey="open" name="Open" stackId="a" fill="#243145" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </Panel>
  );
}

export function WeekChart({ s }: { s: DashboardStats | null }) {
  const data = (s?.next_7_days ?? []).map((d) => ({ ...d, label: formatDate(d.date, false) }));
  const any = data.some((d) => d.confirmed || d.cancelled);
  return (
    <Panel title="Next 7 days" note="Confirmed and cancelled appointments by date">
      {!any ? (
        <Empty>Nothing booked this week yet.</Empty>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={data} barCategoryGap={14}>
            <CartesianGrid vertical={false} stroke="#1a2433" />
            <XAxis dataKey="label" {...AXIS} />
            <YAxis {...AXIS} allowDecimals={false} width={24} />
            <Tooltip {...TOOLTIP} />
            <Bar dataKey="confirmed" name="Confirmed" fill="#46d6b8" radius={[3, 3, 0, 0]} />
            <Bar dataKey="cancelled" name="Cancelled" fill="#e88a90" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </Panel>
  );
}

export function ActivityFeed({ items, highlight }: { items: Appointment[]; highlight: Record<number, { kind: string }> }) {
  return (
    <Panel title="Recent activity" className="h-full">
      {items.length === 0 ? (
        <Empty>
          <span>
            No bookings yet.<br />
            <Link to="/voice" className="text-accent hover:underline">Start a call</Link> to make the first one.
          </span>
        </Empty>
      ) : (
        <ul className="-my-1">
          {items.map((a) => (
            <li
              key={`${a.id}-${a.updated_at}`}
              className={cn(
                "flex items-center justify-between gap-3 rounded-md px-2 py-2.5",
                highlight[a.id]?.kind === "booked" && "animate-flash",
                highlight[a.id]?.kind === "cancelled" && "animate-flashRose",
              )}
            >
              <div className="min-w-0">
                <p className="truncate text-sm">
                  {a.status === "confirmed" ? "Booked" : "Cancelled"} · {a.doctor_name}
                </p>
                <p className="text-xs text-mute">
                  {formatDate(a.appointment_date)}, {formatTime(a.appointment_time)} · {a.patient_phone}
                </p>
              </div>
              <div className="shrink-0 text-right">
                <StatusPill status={a.status} />
                <p className="mt-1 text-[11px] text-faint">{timeAgo(a.updated_at)}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}

export function VoiceStatus({ health }: { health: Health | null }) {
  const v = health?.voice;
  const state = !v ? "Checking" : v.ready ? (v.active_calls ? "On a call" : "Ready") : "Needs setup";
  const dot = !v ? "bg-faint" : v.ready ? "bg-accent" : "bg-amber";
  return (
    <Panel title="Voice agent">
      <div className="flex items-center gap-2.5 text-sm">
        <span className={cn("h-2 w-2 rounded-full", dot)} />
        {state}
      </div>
      <dl className="mt-4 space-y-2 text-xs">
        {[["Speech to text", v?.stt], ["Language model", v?.llm], ["Text to speech", v?.tts]].map(([k, val]) => (
          <div key={k} className="flex justify-between gap-3">
            <dt className="text-mute">{k}</dt>
            <dd>{val ?? "–"}</dd>
          </div>
        ))}
      </dl>
      {v && !v.ready && (
        <p className="mt-4 text-xs text-amber">
          {!v.pipecat_installed ? "Pipecat isn't installed on the server." : `Missing ${v.missing_keys.join(", ")} in .env.`}
        </p>
      )}
      <Link to="/voice" className="mt-5 inline-flex text-sm text-accent hover:underline">Open voice agent</Link>
    </Panel>
  );
}
