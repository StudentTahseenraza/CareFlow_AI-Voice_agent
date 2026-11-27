import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Toaster } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { EventsProvider } from "@/context/EventsContext";
import AppointmentsPage from "@/pages/Appointments";
import DoctorsPage from "@/pages/Doctors";
import OverviewPage from "@/pages/Overview";
import VoiceAgentPage from "@/pages/VoiceAgent";

export default function App() {
  return (
    <BrowserRouter>
      <EventsProvider>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<OverviewPage />} />
            <Route path="voice" element={<VoiceAgentPage />} />
            <Route path="doctors" element={<DoctorsPage />} />
            <Route path="appointments" element={<AppointmentsPage />} />
          </Route>
        </Routes>
        <Toaster theme="dark" position="top-right" toastOptions={{ style: { background: "#131b27", border: "1px solid #243145", color: "#f1ede4" } }} />
      </EventsProvider>
    </BrowserRouter>
  );
}
