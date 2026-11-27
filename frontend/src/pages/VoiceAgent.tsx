import { PageHeader } from "@/components/layout/AppShell";
import { ContextPanel } from "@/components/voice/ContextPanel";
import { PhoneCall } from "@/components/voice/PhoneCall";
import { useVoiceCall } from "@/hooks/useVoiceCall";

export default function VoiceAgentPage() {
  const call = useVoiceCall();
  const active = call.state === "connected" || call.state === "ending";
  return (
    <>
      <PageHeader title="Voice agent" subtitle="Talk to CareFlow the way a patient would. Bookings appear on the dashboard as they happen." />
      <div className="grid items-start gap-12 lg:grid-cols-[380px_1fr]">
        <PhoneCall call={call} />
        <div className="max-w-md lg:pt-2">
          <ContextPanel context={call.context} active={active} />
        </div>
      </div>
    </>
  );
}
