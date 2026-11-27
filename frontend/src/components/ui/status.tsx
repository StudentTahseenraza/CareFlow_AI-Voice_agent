import { cn } from "@/lib/utils";

const styles: Record<string, string> = {
  confirmed: "text-accent bg-accent-dim",
  available: "text-accent bg-accent-dim",
  cancelled: "text-rose bg-rose-dim",
  fully_booked: "text-amber bg-amber/10",
};
const labels: Record<string, string> = {
  confirmed: "Confirmed",
  available: "Available",
  cancelled: "Cancelled",
  fully_booked: "Fully booked",
};

export function StatusPill({ status, className }: { status: string; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium", styles[status], className)}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {labels[status] ?? status}
    </span>
  );
}
