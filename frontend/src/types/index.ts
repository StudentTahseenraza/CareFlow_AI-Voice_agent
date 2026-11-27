export interface Doctor {
  id: number;
  name: string;
  speciality: string;
  qualification: string;
  experience_years: number;
  consultation_fee: number;
  available_days: string[];
  profile_image: string | null;
  is_active: boolean;
  available_slots: number;
  slots_today: number;
  next_available: string | null;
  status: "available" | "fully_booked";
}

export interface Slot {
  id: number;
  doctor_id: number;
  appointment_date: string;
  start_time: string;
  end_time: string;
  status: "available" | "booked";
}

export interface Appointment {
  id: number;
  patient_phone: string;
  doctor_id: number;
  doctor_name: string;
  speciality: string;
  slot_id: number;
  appointment_date: string;
  appointment_time: string;
  status: "confirmed" | "cancelled";
  created_at: string;
  updated_at: string;
}

export interface DashboardStats {
  total_doctors: number;
  available_slots_today: number;
  total_appointments: number;
  confirmed: number;
  cancelled: number;
  today_appointments: number;
  today_by_hour: { hour: string; booked: number; open: number }[];
  next_7_days: { date: string; confirmed: number; cancelled: number }[];
  by_speciality: { speciality: string; count: number }[];
  recent: Appointment[];
}

export interface Health {
  status: string;
  voice: {
    ready: boolean;
    pipecat_installed: boolean;
    missing_keys: string[];
    active_calls: number;
    stt: string;
    llm: string;
    tts: string;
  };
}

export interface ServerEvent {
  type: string;
  ts: string;
  call_id?: string;
  [key: string]: any;
}

export interface SessionState {
  phone_number: string | null;
  phone_confirmed: boolean;
  speciality: string | null;
  doctor: string | null;
  requested_date: string | null;
  slot_id: number | null;
  state: string;
}

export type CallState = "idle" | "connecting" | "connected" | "ending" | "ended";

export interface TimelineItem {
  id: string;
  kind: "user" | "assistant" | "tool" | "booking" | "cancellation" | "system";
  text: string;
  ts: string;
  status?: "running" | "ok" | "failed";
  detail?: string;
  meta?: Appointment;
}
