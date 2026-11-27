import { PageHeader } from "@/components/layout/AppShell";
import { ActivityFeed, StatStrip, TodayChart, VoiceStatus, WeekChart } from "@/components/dashboard/Widgets";
import { useEvents } from "@/context/EventsContext";
import { useLive } from "@/hooks/useLive";
import { api } from "@/services/api";

export default function OverviewPage() {
  const { highlights } = useEvents();
  const stats = useLive(api.stats);
  const health = useLive(api.health);
  const today = new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });

  return (
    <>
      <PageHeader title="Overview" subtitle={today} />
      {stats.error && (
        <p role="alert" className="mb-6 rounded-md border border-rose/30 bg-rose-dim px-4 py-3 text-sm text-rose">
          Can’t reach the backend: {stats.error}. Start it with <code>uvicorn app.main:app --reload</code>.
        </p>
      )}
      <StatStrip s={stats.data} />
      <div className="mt-8 grid gap-5 lg:grid-cols-2">
        <TodayChart s={stats.data} />
        <WeekChart s={stats.data} />
      </div>
      <div className="mt-5 grid gap-5 lg:grid-cols-[1fr_320px]">
        <ActivityFeed items={stats.data?.recent ?? []} highlight={highlights} />
        <VoiceStatus health={health.data} />
      </div>
    </>
  );
}
