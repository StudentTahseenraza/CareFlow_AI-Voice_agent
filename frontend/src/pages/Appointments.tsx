import { Search } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { PageHeader } from "@/components/layout/AppShell";
import { Input } from "@/components/ui/input";
import { StatusPill } from "@/components/ui/status";
import { useEvents } from "@/context/EventsContext";
import { useLive } from "@/hooks/useLive";
import { cn, formatDate, formatTime, timeAgo } from "@/lib/utils";
import { api } from "@/services/api";
import type { Appointment } from "@/types";

const FILTERS = [
  ["all", "All"], ["confirmed", "Confirmed"], ["cancelled", "Cancelled"], ["today", "Today"], ["upcoming", "Upcoming"],
] as const;
const COLS = "md:grid-cols-[64px_130px_minmax(0,1.4fr)_120px_90px_110px_100px]";

export default function AppointmentsPage() {
  const [filter, setFilter] = useState<string>("all");
  const [q, setQ] = useState("");
  const { highlights } = useEvents();
  const { data, error, loading } = useLive(() => api.appointments(filter), [filter]);
  const rows = (data ?? []).filter((a) => !q || a.patient_phone.includes(q.replace(/\D/g, "")) || String(a.id) === q);

  const flash = (a: Appointment) =>
    highlights[a.id]?.kind === "booked" ? "animate-flash" : highlights[a.id]?.kind === "cancelled" ? "animate-flashRose" : "";

  return (
    <>
      <PageHeader title="Appointments" subtitle="Updates the moment the voice agent books or cancels." />
      <div className="mb-5 flex flex-wrap items-center gap-3">
        <div className="relative w-full sm:w-64">
          <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Phone number or ID" className="pl-9" aria-label="Search appointments" />
        </div>
        <div className="flex gap-1.5 overflow-x-auto" role="tablist" aria-label="Filter appointments">
          {FILTERS.map(([key, label]) => (
            <button
              key={key}
              role="tab"
              aria-selected={filter === key}
              onClick={() => setFilter(key)}
              className={cn(
                "shrink-0 rounded-full px-3 py-1 text-xs transition-colors",
                filter === key ? "bg-paper text-ink-950" : "bg-ink-800 text-mute hover:text-paper",
              )}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {error && <p role="alert" className="text-sm text-rose">{error}</p>}
      {!loading && rows.length === 0 && !error ? (
        <div className="rounded-xl border border-dashed border-ink-600 px-6 py-16 text-center">
          <p className="text-sm">{filter === "all" && !q ? "No appointments yet." : "Nothing matches this filter."}</p>
          <p className="mt-1 text-sm text-mute">
            <Link to="/voice" className="text-accent hover:underline">Start a call</Link> and book one by voice.
          </p>
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-ink-700 bg-ink-900">
          <div className={cn("hidden gap-x-4 border-b border-ink-700 px-4 py-2.5 text-xs text-mute md:grid", COLS)}>
            <span>ID</span><span>Patient</span><span>Doctor</span><span>Date</span><span>Time</span><span>Status</span><span>Booked</span>
          </div>
          {rows.map((a) => (
            <div key={`${a.id}-${a.updated_at}`} className={cn("border-b border-ink-700 last:border-0", flash(a))}>
              {/* desktop */}
              <div className={cn("hidden items-center gap-x-4 px-4 py-3 text-sm md:grid", COLS)}>
                <span className="tabular-nums text-mute">#{a.id}</span>
                <span className="tabular-nums">{a.patient_phone}</span>
                <span className="min-w-0"><span className="block truncate">{a.doctor_name}</span><span className="text-xs text-mute">{a.speciality}</span></span>
                <span>{formatDate(a.appointment_date)}</span>
                <span className="tabular-nums">{formatTime(a.appointment_time)}</span>
                <StatusPill status={a.status} />
                <span className="text-xs text-mute">{timeAgo(a.created_at)}</span>
              </div>
              {/* mobile */}
              <div className="space-y-1.5 px-4 py-3.5 text-sm md:hidden">
                <div className="flex items-center justify-between gap-3">
                  <span className="truncate font-medium">{a.doctor_name}</span>
                  <StatusPill status={a.status} />
                </div>
                <p className="text-xs text-mute">{a.speciality} · {formatDate(a.appointment_date)}, {formatTime(a.appointment_time)}</p>
                <p className="text-xs text-faint tabular-nums">#{a.id} · {a.patient_phone} · booked {timeAgo(a.created_at)}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
