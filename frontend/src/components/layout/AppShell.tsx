import { CalendarCheck, LayoutGrid, Phone, Stethoscope } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { useEvents } from "@/context/EventsContext";
import { cn } from "@/lib/utils";

const NAV = [
  { to: "/", label: "Overview", icon: LayoutGrid, end: true },
  { to: "/voice", label: "Voice agent", icon: Phone },
  { to: "/doctors", label: "Doctors", icon: Stethoscope },
  { to: "/appointments", label: "Appointments", icon: CalendarCheck },
];

function Mark() {
  return (
    <div className="flex items-center gap-2.5">
      <svg width="26" height="26" viewBox="0 0 26 26" fill="none" aria-hidden>
        <rect width="26" height="26" rx="7" fill="#46d6b8" />
        <path d="M5 13h3.2l2-5.5 3.6 11 2.4-5.5H21" stroke="#06231d" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span className="text-[15px] font-semibold tracking-tight">CareFlow</span>
    </div>
  );
}

export function AppShell() {
  const { connected } = useEvents();
  return (
    <div className="min-h-screen md:pl-60">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 flex-col border-r border-ink-700 bg-ink-900 px-4 py-6 md:flex">
        <div className="px-2"><Mark /></div>
        <nav className="mt-9 flex flex-1 flex-col gap-0.5">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors",
                  isActive ? "bg-ink-700 text-paper" : "text-mute hover:bg-ink-800 hover:text-paper",
                )
              }
            >
              <Icon size={17} strokeWidth={1.8} />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="space-y-2 px-2 text-xs text-faint">
          <div className="flex items-center gap-2">
            <span className={cn("h-1.5 w-1.5 rounded-full", connected ? "bg-accent" : "bg-amber")} />
            {connected ? "Live updates on" : "Reconnecting…"}
          </div>
          <p>Demo data is fictional.</p>
        </div>
      </aside>

      <main className="mx-auto max-w-6xl px-5 pb-28 pt-8 md:px-10 md:pb-12 md:pt-10">
        <div className="mb-8 md:hidden"><Mark /></div>
        <Outlet />
      </main>

      <nav className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-4 border-t border-ink-700 bg-ink-900/95 pb-[env(safe-area-inset-bottom)] backdrop-blur md:hidden">
        {NAV.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              cn("flex flex-col items-center gap-1 py-2.5 text-[11px]", isActive ? "text-accent" : "text-mute")
            }
          >
            <Icon size={19} strokeWidth={1.8} />
            {label.split(" ")[0]}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: React.ReactNode }) {
  return (
    <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-mute">{subtitle}</p>}
      </div>
      {actions}
    </header>
  );
}
