import { AlertTriangle, CalendarCheck, CalendarX, Check, Loader2, Wrench } from "lucide-react";
import { useEffect, useRef } from "react";
import { clock, cn } from "@/lib/utils";
import type { TimelineItem } from "@/types";

function Row({ item }: { item: TimelineItem }) {
  const time = <span className="mt-1 block text-[10px] text-faint">{clock(item.ts)}</span>;

  switch (item.kind) {
    case "user":
      return (
        <div className="flex flex-col items-end">
          <div className="max-w-[82%] rounded-2xl rounded-br-sm bg-ink-600 px-3.5 py-2 text-sm">{item.text}</div>
          {time}
        </div>
      );
    case "assistant":
      return (
        <div className="flex flex-col items-start">
          <div className="max-w-[86%] rounded-2xl rounded-bl-sm border border-accent/20 bg-accent-dim px-3.5 py-2 text-sm">{item.text}</div>
          {time}
        </div>
      );
    case "tool": {
      const Icon = item.status === "running" ? Loader2 : item.status === "failed" ? AlertTriangle : Check;
      return (
        <div className="flex items-start justify-center gap-2 px-2 text-xs text-mute">
          <Wrench size={12} className="mt-0.5 shrink-0 text-faint" />
          <div className="min-w-0 text-center">
            <span className="inline-flex items-center gap-1.5">
              {item.text}
              <Icon size={12} className={cn(item.status === "running" && "animate-spin", item.status === "failed" ? "text-amber" : "text-accent")} />
            </span>
            {item.detail && <span className="mt-0.5 block text-[11px] text-amber/90">{item.detail}</span>}
          </div>
        </div>
      );
    }
    case "booking":
      return (
        <div className="flex gap-2.5 rounded-lg border-l-2 border-accent bg-ink-800 px-3 py-2.5 text-xs">
          <CalendarCheck size={15} className="mt-px shrink-0 text-accent" />
          <div>{item.text}{time}</div>
        </div>
      );
    case "cancellation":
      return (
        <div className="flex gap-2.5 rounded-lg border-l-2 border-rose bg-ink-800 px-3 py-2.5 text-xs">
          <CalendarX size={15} className="mt-px shrink-0 text-rose" />
          <div>{item.text}{time}</div>
        </div>
      );
    default:
      return <div className="text-center text-xs text-faint">{item.text}</div>;
  }
}

export function Transcript({ items }: { items: TimelineItem[] }) {
  const box = useRef<HTMLDivElement>(null);

  // Block body on purpose: an effect must return nothing or a cleanup function.
  // Scroll only this panel (scrollIntoView can also scroll the whole page).
  useEffect(() => {
    const el = box.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [items]);

  return (
    <div
      ref={box}
      className="flex-1 space-y-3 overflow-y-auto px-5 py-3"
      role="log"
      aria-live="polite"
      aria-label="Live transcript"
    >
      {items.length === 0 && <p className="pt-6 text-center text-sm text-faint">The transcript appears here as you talk.</p>}
      {items.map((i) => <Row key={i.id} item={i} />)}
    </div>
  );
}