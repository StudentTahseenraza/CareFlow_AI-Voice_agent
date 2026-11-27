import { motion } from "framer-motion";
import { Check, X } from "lucide-react";
import { formatDate, formatTime } from "@/lib/utils";
import type { Appointment } from "@/types";

/** Confirmation card shown inside the phone after a booking or cancellation. */
export function ResultCard({ appt, kind, onClose }: { appt: Appointment; kind: "booked" | "cancelled"; onClose: () => void }) {
  const booked = kind === "booked";
  return (
    <motion.div
      initial={{ y: 40, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      exit={{ y: 40, opacity: 0 }}
      transition={{ type: "spring", stiffness: 320, damping: 30 }}
      className="absolute inset-x-4 bottom-[104px] z-10 rounded-2xl border border-ink-600 bg-ink-800 p-4 shadow-panel"
      role="status"
    >
      <button onClick={onClose} className="absolute right-3 top-3 text-faint hover:text-paper" aria-label="Dismiss">
        <X size={15} />
      </button>
      <div className="flex items-center gap-3">
        <motion.span
          initial={{ scale: 0.4 }}
          animate={{ scale: 1 }}
          transition={{ type: "spring", stiffness: 400, damping: 14, delay: 0.1 }}
          className={`grid h-9 w-9 place-items-center rounded-full ${booked ? "bg-accent text-accent-ink" : "bg-rose text-ink-950"}`}
        >
          {booked ? <Check size={18} strokeWidth={2.5} /> : <X size={18} strokeWidth={2.5} />}
        </motion.span>
        <div>
          <p className="text-sm font-semibold">{booked ? "Appointment confirmed" : "Appointment cancelled"}</p>
          <p className="text-xs text-mute">Reference #{appt.id}</p>
        </div>
      </div>
      <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-xs">
        <dt className="text-faint">Doctor</dt><dd>{appt.doctor_name} · {appt.speciality}</dd>
        <dt className="text-faint">When</dt><dd>{formatDate(appt.appointment_date)}, {formatTime(appt.appointment_time)}</dd>
        <dt className="text-faint">Patient</dt><dd>{appt.patient_phone}</dd>
      </dl>
    </motion.div>
  );
}

