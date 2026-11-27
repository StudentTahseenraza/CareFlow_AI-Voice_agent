import { Search } from "lucide-react";
import { useMemo, useState } from "react";
import { DoctorRow } from "@/components/doctors/DoctorRow";
import { DoctorSheet } from "@/components/doctors/DoctorSheet";
import { PageHeader } from "@/components/layout/AppShell";
import { Input } from "@/components/ui/input";
import { useLive } from "@/hooks/useLive";
import { cn } from "@/lib/utils";
import { api } from "@/services/api";
import type { Doctor } from "@/types";

export default function DoctorsPage() {
  const { data, error, loading } = useLive(api.doctors);
  const [q, setQ] = useState("");
  const [spec, setSpec] = useState("All");
  const [openId, setOpenId] = useState<number | null>(null);

  const specialities = useMemo(() => ["All", ...Array.from(new Set((data ?? []).map((d) => d.speciality))).sort()], [data]);
  const shown = (data ?? []).filter(
    (d) =>
      (spec === "All" || d.speciality === spec) &&
      (!q || `${d.name} ${d.speciality}`.toLowerCase().includes(q.toLowerCase())),
  );
  const open: Doctor | null = data?.find((d) => d.id === openId) ?? null;

  return (
    <>
      <PageHeader title="Doctors" subtitle="Fictional demo providers and their live availability." />
      <div className="mb-5 flex flex-wrap items-center gap-3">
        <div className="relative w-full sm:w-72">
          <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name or speciality" className="pl-9" aria-label="Search doctors" />
        </div>
        <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Filter by speciality">
          {specialities.map((s) => (
            <button
              key={s}
              role="tab"
              aria-selected={spec === s}
              onClick={() => setSpec(s)}
              className={cn(
                "rounded-full px-3 py-1 text-xs transition-colors",
                spec === s ? "bg-paper text-ink-950" : "bg-ink-800 text-mute hover:text-paper",
              )}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {error && <p role="alert" className="text-sm text-rose">{error}</p>}
      {loading && <p className="text-sm text-faint">Loading doctors…</p>}
      {!loading && shown.length === 0 && !error && (
        <div className="rounded-xl border border-dashed border-ink-600 px-6 py-14 text-center">
          <p className="text-sm">No doctors match that search.</p>
          <button onClick={() => { setQ(""); setSpec("All"); }} className="mt-2 text-sm text-accent hover:underline">Clear filters</button>
        </div>
      )}
      <div className="rounded-xl border border-ink-700 bg-ink-900 px-3">
        {shown.map((d) => <DoctorRow key={d.id} d={d} onOpen={() => setOpenId(d.id)} />)}
      </div>
      <DoctorSheet doctor={open} onClose={() => setOpenId(null)} />
    </>
  );
}
