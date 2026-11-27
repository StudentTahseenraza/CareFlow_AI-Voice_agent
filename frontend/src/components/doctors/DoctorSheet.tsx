import { Link } from "react-router-dom";
import { Sheet } from "@/components/ui/sheet";
import { StatusPill } from "@/components/ui/status";
import { Avatar, DayDots } from "@/components/doctors/DoctorRow";
import { useLive } from "@/hooks/useLive";
import { api } from "@/services/api";
import { formatDate, formatTime, rupees } from "@/lib/utils";
import type { Doctor, Slot } from "@/types";

function Slots({ doctorId }: { doctorId: number }) {
  const { data, loading, error } = useLive(() => api.slots(doctorId), [doctorId]);
  if (loading) return <p className="text-sm text-faint">Loading slots…</p>;
  if (error) return <p className="text-sm text-rose">{error}</p>;
  if (!data?.length) return <p className="text-sm text-faint">No open slots in the next two weeks.</p>;

  const byDate = data.reduce<Record<string, Slot[]>>((acc, s) => ((acc[s.appointment_date] ??= []).push(s), acc), {});
  return (
    <div className="space-y-4">
      {Object.entries(byDate).map(([date, slots]) => (
        <div key={date}>
          <p className="mb-2 text-xs text-mute">{formatDate(date)}</p>
          <div className="flex flex-wrap gap-1.5">
            {slots.map((s) => (
              <span key={s.id} className="rounded-md border border-ink-600 px-2.5 py-1 text-xs tabular-nums">
                {formatTime(s.start_time)}
              </span>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

export function DoctorSheet({ doctor, onClose }: { doctor: Doctor | null; onClose: () => void }) {
  return (
    <Sheet open={!!doctor} onOpenChange={(o) => !o && onClose()} title={doctor?.name ?? ""}>
      {doctor && (
        <div className="space-y-6">
          <div className="flex items-center gap-4">
            <Avatar name={doctor.name} size="lg" />
            <div>
              <p className="text-sm">{doctor.speciality}</p>
              <p className="text-xs text-mute">{doctor.qualification}</p>
              <div className="mt-2"><StatusPill status={doctor.status} /></div>
            </div>
          </div>
          <dl className="grid grid-cols-3 gap-4 border-y border-ink-700 py-4 text-sm">
            <div><dt className="text-xs text-mute">Experience</dt><dd className="mt-1">{doctor.experience_years} years</dd></div>
            <div><dt className="text-xs text-mute">Consultation</dt><dd className="mt-1">{rupees(doctor.consultation_fee)}</dd></div>
            <div><dt className="text-xs text-mute">Open slots</dt><dd className="mt-1">{doctor.available_slots}</dd></div>
          </dl>
          <div>
            <p className="mb-2 text-xs text-mute">Available days</p>
            <DayDots days={doctor.available_days} />
          </div>
          <div>
            <h3 className="mb-3 text-sm font-semibold">Open slots</h3>
            <Slots doctorId={doctor.id} />
          </div>
          <Link to="/voice" className="inline-flex text-sm text-accent hover:underline">Book by voice</Link>
        </div>
      )}
    </Sheet>
  );
}
