import { AnimatePresence, motion } from "framer-motion";
import { useState } from "react";
import { Mic, MicOff, Phone, PhoneOff, Signal } from "lucide-react";
import { Waveform } from "@/components/voice/Waveform";
import { ResultCard } from "@/components/voice/ResultCard";
import { Transcript } from "@/components/voice/Transcript";
import type { useVoiceCall } from "@/hooks/useVoiceCall";
import { cn, mmss } from "@/lib/utils";

type Call = ReturnType<typeof useVoiceCall>;

const STATUS: Record<Call["state"], string> = {
  idle: "Ready to call",
  connecting: "Calling…",
  connected: "Connected",
  ending: "Ending call…",
  ended: "Call ended",
};
const QUALITY = { good: "Strong", fair: "Fair", poor: "Weak", unknown: "Checking" } as const;
const QUALITY_COLOR = { good: "text-accent", fair: "text-amber", poor: "text-rose", unknown: "text-faint" } as const;

export function PhoneCall({ call }: { call: Call }) {
  const { state, error, muted, seconds, timeline, speaker, quality, booking, cancellation } = call;
  const live = state === "connected" || state === "ending";
  const showTranscript = live || state === "ended";
  const [dismissed, setDismissed] = useState<string | null>(null);

  // show whichever of booking / cancellation happened most recently in this call
  const latest =
    cancellation && (!booking || cancellation.updated_at >= booking.updated_at)
      ? { appt: cancellation, kind: "cancelled" as const, key: `c${cancellation.id}-${cancellation.updated_at}` }
      : booking
        ? { appt: booking, kind: "booked" as const, key: `b${booking.id}` }
        : null;

  return (
    <div className="relative mx-auto flex h-[680px] w-full max-w-[380px] flex-col overflow-hidden rounded-[40px] border border-ink-600 bg-ink-900 shadow-phone">
      {/* header */}
      <div className="flex items-center gap-3 px-6 pb-4 pt-7">
        <div className="relative">
          {state === "connecting" && (
            <>
              <span className="absolute inset-0 rounded-full bg-accent/40 animate-ring" />
              <span className="absolute inset-0 rounded-full bg-accent/40 animate-ring [animation-delay:0.8s]" />
            </>
          )}
          <div className="relative grid h-11 w-11 place-items-center rounded-full bg-accent text-accent-ink">
            <svg width="22" height="22" viewBox="0 0 26 26" fill="none" aria-hidden>
              <path d="M3 13h4.2l2.3-6.5 4 12 2.7-6H23" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold">CareFlow Assistant</p>
          <p className="text-xs text-mute" aria-live="polite">
            {state === "connected" ? <span className="tabular-nums">{mmss(seconds)} · Connected</span>
              : state === "ended" ? <span className="tabular-nums">Call ended · {mmss(seconds)}</span>
              : STATUS[state]}
          </p>
        </div>
        {live && (
          <div className={cn("flex items-center gap-1 text-[11px]", QUALITY_COLOR[quality])} title="Round-trip to the server">
            <Signal size={13} /> {QUALITY[quality]}
          </div>
        )}
      </div>

      {/* speaking indicator + waveform */}
      {live && (
        <div className="px-6">
          <Waveform getData={call.getFrequencyData} />
          <div className="mt-2 flex h-5 items-center justify-center gap-4 text-xs" aria-live="polite">
            <span className={cn("transition-colors", speaker === "bot" ? "text-accent" : "text-faint")}>
              {speaker === "bot" ? "● Assistant speaking" : "Assistant"}
            </span>
            <span className={cn("transition-colors", speaker === "user" ? "text-paper" : "text-faint")}>
              {speaker === "user" ? "● You’re speaking" : muted ? "You’re muted" : "You"}
            </span>
          </div>
        </div>
      )}

      {/* body */}
      {showTranscript ? (
        <Transcript items={timeline} />
      ) : (
        <div className="flex flex-1 flex-col items-center justify-center px-8 text-center">
          {state === "connecting" ? (
            <p className="text-sm text-mute">Connecting you to the assistant…</p>
          ) : (
            <>
              <p className="text-base font-medium">Book or cancel by voice</p>
              <p className="mt-2 max-w-[260px] text-sm text-mute">
                Allow the microphone, then say your 10-digit phone number when the assistant asks.
              </p>
            </>
          )}
          {error && (
            <div role="alert" className="mt-6 rounded-lg border border-rose/30 bg-rose-dim px-4 py-3 text-left text-sm text-rose">
              {error}
            </div>
          )}
        </div>
      )}
      {state === "ended" && error && (
        <div role="alert" className="mx-5 mb-2 rounded-lg border border-rose/30 bg-rose-dim px-3 py-2 text-xs text-rose">{error}</div>
      )}

      <AnimatePresence>
        {latest && live && dismissed !== latest.key && (
          <ResultCard key={latest.key} appt={latest.appt} kind={latest.kind} onClose={() => setDismissed(latest.key)} />
        )}
      </AnimatePresence>

      {/* controls */}
      <div className="flex items-center justify-center gap-6 border-t border-ink-700 bg-ink-900 px-6 pb-8 pt-5">
        {state === "idle" || state === "ended" ? (
          <button
            onClick={() => { call.reset(); void call.start(); }}
            className="flex h-14 items-center gap-2.5 rounded-full bg-accent px-8 text-sm font-semibold text-accent-ink transition-transform hover:scale-[1.03] active:scale-95"
          >
            <Phone size={18} /> {state === "ended" ? "Call again" : "Start call"}
          </button>
        ) : (
          <>
            <button
              onClick={call.toggleMute}
              disabled={state !== "connected"}
              aria-pressed={muted}
              aria-label={muted ? "Unmute microphone" : "Mute microphone"}
              className={cn(
                "grid h-14 w-14 place-items-center rounded-full transition-colors disabled:opacity-40",
                muted ? "bg-paper text-ink-950" : "bg-ink-700 text-paper hover:bg-ink-600",
              )}
            >
              {muted ? <MicOff size={20} /> : <Mic size={20} />}
            </button>
            <motion.button
              layout
              onClick={() => void call.end()}
              disabled={state === "ending"}
              aria-label="End call"
              className="grid h-14 w-14 place-items-center rounded-full bg-rose text-ink-950 transition-transform hover:scale-105 active:scale-95 disabled:opacity-50"
            >
              <PhoneOff size={20} />
            </motion.button>
          </>
        )}
      </div>
    </div>
  );
}
