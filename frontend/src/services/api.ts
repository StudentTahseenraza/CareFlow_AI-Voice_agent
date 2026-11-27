import type { Appointment, DashboardStats, Doctor, Health, Slot } from "@/types";

export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...init });
  if (!res.ok) {
    let message = res.statusText;
    let code: string | undefined;
    try {
      const body = await res.json();
      const d = body.detail;
      message = typeof d === "string" ? d : d?.message ?? message;
      code = d?.code;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, message, code);
  }
  return res.json();
}

export const api = {
  health: () => request<Health>("/api/health"),
  stats: () => request<DashboardStats>("/api/dashboard/stats"),
  doctors: () => request<Doctor[]>("/api/doctors"),
  slots: (doctorId: number) => request<Slot[]>(`/api/doctors/${doctorId}/slots`),
  appointments: (filter: string) => request<Appointment[]>(`/api/appointments?filter=${filter}`),
  voiceStart: () => request<{ call_id: string; offer_endpoint: string }>("/api/voice/start", { method: "POST" }),
  voiceEnd: (callId: string) =>
    request<{ status: string }>("/api/voice/end", { method: "POST", body: JSON.stringify({ call_id: callId }) }),
};
