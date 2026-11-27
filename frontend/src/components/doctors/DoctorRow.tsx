import { StatusPill } from "@/components/ui/status";
import { cn, formatDate, formatTime, initials, rupees } from "@/lib/utils";
import type { Doctor } from "@/types";

const WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function Avatar({ name, size = "md" }: { name: string; size?: "md" | "lg" }) {
  return (
    <span
      className={cn(
        "grid shrink-0 place-items-center rounded-full bg-ink-600 font-medium text-paper",
        size === "lg" ? "h-14 w-14 text-base" : "h-10 w-10 text-sm",
      )}
      aria-hidden
    >
      {initials(name)}
    </span>
  );
}

export function DayDots({ days }: { days: string[] }) {
  return (
    <div className="flex gap-1" aria-label={`Available ${days.join(", ")}`}>
      {WEEK.map((d) => (
        <span
          key={d}
          className={cn(
            "grid h-6 w-6 place-items-center rounded text-[10px]",
            days.includes(d) ? "bg-accent-dim text-accent" : "text-faint",
          )}
        >
          {d[0]}
        </span>
      ))}
    </div>
  );
}

export function DoctorRow({ d, onOpen }: { d: Doctor; onOpen: () => void }) {
  const next = d.next_available ? d.next_available.split(" ") : null;
  return (
    <button
      onClick={onOpen}
      className="grid w-full grid-cols-[auto_1fr] items-center gap-x-4 gap-y-3 border-b border-ink-700 px-2 py-4 text-left transition-colors last:border-0 hover:bg-ink-800
                 md:grid-cols-[auto_minmax(0,1.4fr)_minmax(0,1fr)_auto_160px_auto] md:gap-y-0"
    >
      <Avatar name={d.name} />
      <div className="min-w-0">
        <p className="truncate text-sm font-medium">{d.name}</p>
        <p className="truncate text-xs text-mute">{d.speciality} · {d.qualification}</p>
      </div>
      <p className="col-start-2 text-xs text-mute md:col-start-auto">
        {d.experience_years} yrs · {rupees(d.consultation_fee)}
      </p>
      <div className="col-start-2 md:col-start-auto"><DayDots days={d.available_days} /></div>
      <p className="col-start-2 text-xs text-mute md:col-start-auto">
        {next ? <>Next: {formatDate(next[0], false)}, {formatTime(next[1])}</> : "No open slots"}
        <span className="block text-faint">{d.available_slots} open</span>
      </p>
      <div className="col-start-2 md:col-start-auto"><StatusPill status={d.status} /></div>
    </button>
  );
}
