import { Check, Minus } from "lucide-react";
import { useLive } from "@/hooks/useLive";
import { api } from "@/services/api";
import { formatDate } from "@/lib/utils";
import type { SessionState } from "@/types";

const STAGE: Record<string, string> = {
  greeting: "Greeting",
  awaiting_phone: "Asking for phone number",
  confirming_phone: "Confirming phone number",
  identified: "Patient identified",
  offering_slots: "Offering slots",
  confirming_booking: "Confirming booking",
  booked: "Booked",
  choosing_cancellation: "Choosing appointment to cancel",
  confirming_cancellation: "Confirming cancellation",
  cancelled: "Cancelled",
};

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-ink-700 py-2.5 text-sm last:border-0">
      <dt className="text-mute">{label}</dt>
      <dd className="text-right">{children ?? <Minus size={14} className="inline text-faint" />}</dd>
    </div>
  );
}

export function ContextPanel({ context, active }: { context: SessionState | null; active: boolean }) {
  const { data: health } = useLive(api.health);
  const v = health?.voice;
  return (
    <div className="space-y-8">
      <section>
        <h2 className="text-sm font-semibold">What the agent knows</h2>
        <p className="mb-2 mt-1 text-xs text-mute">State kept for this call only.</p>
        <dl>
          <Row label="Phone number">
            {context?.phone_number ? (
              <span className="inline-flex items-center gap-2 tabular-nums">
                {context.phone_number}
                {context.phone_confirmed && <Check size={14} className="text-accent" aria-label="confirmed" />}
              </span>
            ) : null}
          </Row>
          <Row label="Speciality">{context?.speciality}</Row>
          <Row label="Date requested">{context?.requested_date && /^\d{4}-/.test(context.requested_date) ? formatDate(context.requested_date) : context?.requested_date}</Row>
          <Row label="Selected doctor">{context?.doctor}</Row>
          <Row label="Stage">{active ? STAGE[context?.state ?? "greeting"] ?? context?.state : null}</Row>
        </dl>
      </section>
    </div>
  );
}
