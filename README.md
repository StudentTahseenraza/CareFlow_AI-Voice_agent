# CareFlow — AI Voice Doctor Appointment Assistant

<p align="center">
  <img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" />
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white" />
  <img src="https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white" />
  <img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Google_Gemini-8E75FF?style=for-the-badge&logo=googlegemini&logoColor=white" />
  <img src="https://img.shields.io/badge/ElevenLabs-000000?style=for-the-badge&logo=elevenlabs&logoColor=white" />
  <img src="https://img.shields.io/badge/WebRTC-333333?style=for-the-badge&logo=webrtc&logoColor=white" />
  <img src="https://img.shields.io/badge/WebSockets-010101?style=for-the-badge" />
</p>

---

## Overview

**CareFlow** is a browser-based AI voice assistant designed to automate doctor appointment scheduling through natural voice conversations.

Patients can speak naturally with the assistant to find doctors, check available appointment slots, book appointments and cancel existing bookings. A real-time dashboard provides visibility into the conversation, patient context, doctor availability and appointment activity.

Built as an **SDE Intern Round 1 assignment**, CareFlow combines conversational AI, speech processing, WebRTC communication and transactional backend services into a complete full-stack application.

> All doctors, patients and appointment records used in this demo are fictional.

---

## Features

### AI Voice Receptionist
- Real-time browser-based voice conversations.
- Speech-to-text using ElevenLabs Scribe.
- AI conversation processing using Google Gemini.
- Natural spoken responses using ElevenLabs Text-to-Speech.
- Voice activity detection using Silero VAD.
- WebRTC-based audio communication.

### Appointment Management
- Check doctor availability through voice interaction.
- Find doctors based on specialty and requested dates.
- Book appointments through conversational confirmation.
- Cancel existing appointments.
- Prevent duplicate confirmed bookings for the same appointment slot.
- Release cancelled appointment slots.

### Patient Verification & Safety
- Identify patients using the phone number they provide during the conversation.
- Read phone numbers back digit by digit for confirmation.
- Require explicit confirmation before booking or cancelling.
- Restrict booking to appointment slots offered during the current call.
- Enforce booking and cancellation confirmation rules in backend logic.

### Real-Time Dashboard
- Overview of appointment activity and dashboard statistics.
- Live voice conversation interface.
- Conversation transcript and tool activity.
- Live patient context.
- Doctor directory and availability.
- Appointment management.
- Real-time event updates through WebSockets.

---

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS |
| UI Animations | Framer Motion |
| Icons | Lucide React |
| Backend | Python, FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| Voice Orchestration | Pipecat |
| Speech-to-Text | ElevenLabs Scribe |
| Text-to-Speech | ElevenLabs |
| LLM | Google Gemini |
| Voice Activity Detection | Silero VAD |
| Audio Communication | WebRTC, SmallWebRTC |
| Live Updates | WebSockets |

---

## Architecture

```mermaid
flowchart LR
    A[User Microphone] --> B[React Voice Client]
    B --> C[WebRTC]
    C --> D[SmallWebRTC]
    D --> E[ElevenLabs STT]
    E --> F[Silero VAD]
    F --> G[Gemini LLM]
    G --> H{Function Calling}
    H --> I[Availability Tool]
    H --> J[Booking Tool]
    H --> K[Cancellation Tool]
    I --> L[SQLite]
    J --> L
    K --> L
    G --> M[ElevenLabs TTS]
    M --> N[WebRTC Audio Output]
    N --> O[User]
    P[FastAPI REST API] --> L
    Q[WebSocket Event Hub] --> R[Live Dashboard]
```

### Voice Pipeline

The voice interaction pipeline follows this flow:

1. **Audio Input:** The browser captures microphone audio and establishes a WebRTC connection.
2. **Speech Recognition:** ElevenLabs converts speech into text.
3. **Voice Activity Detection:** Silero VAD helps identify speech and conversational turns.
4. **AI Processing:** Google Gemini interprets the user's request and determines the next action.
5. **Tool Execution:** The AI can call backend functions to check availability, book appointments or cancel appointments.
6. **Speech Generation:** ElevenLabs converts the assistant's response into speech.
7. **Audio Output:** The generated audio is delivered to the browser through WebRTC.
8. **Live Dashboard:** Conversation messages, tool activity and appointment events are reflected through WebSocket updates.

---

## How CareFlow Works

### 1. Start a Voice Session

The frontend calls:

```http
POST /api/voice/start
```

The backend creates an isolated session containing the conversational state and relevant patient verification information.

### 2. Establish the WebRTC Connection

The browser sends a WebRTC offer to:

```http
POST /api/offer
```

The backend establishes the connection through SmallWebRTC and initializes the voice pipeline.

### 3. Talk to the AI Assistant

The patient speaks naturally. The assistant interprets requests, asks follow-up questions and uses the registered tools when required.

### 4. Check Doctor Availability

The assistant can check available doctors and appointment slots based on the requested specialty and date.

### 5. Book or Cancel Appointments

The assistant gathers the necessary information, reads back the relevant details and requests confirmation before executing the booking or cancellation.

### 6. Monitor Activity

The dashboard receives real-time conversation and appointment events through WebSockets.

---

## Backend Tools

The AI assistant uses registered backend functions to perform appointment-related actions.

| Tool | Purpose |
|---|---|
| `check_doctor_availability` | Find doctors and available appointment slots |
| `book_appointment` | Book an appointment after confirmation |
| `cancel_appointment` | Cancel an existing appointment after confirmation |

These tools interact with the same backend service layer used by the REST API.

---

## Safety & Validation

Appointment actions are protected through backend validation rather than relying solely on AI instructions.

- **Phone Verification:** The assistant reads back the phone number and requires confirmation.
- **Patient Identification:** Appointment operations use the phone number verified during the current call.
- **Booking Confirmation:** Appointment details must be confirmed before booking.
- **Cancellation Confirmation:** Cancellation details must be confirmed before cancelling.
- **Slot Validation:** Only slots previously offered during the current session are eligible for booking.
- **Duplicate Prevention:** Database constraints and transactional logic prevent duplicate confirmed bookings for the same slot.
- **Transactional Operations:** Booking and cancellation operations use backend transaction logic.

---

## Project Structure

```text
CareFlow/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── database/
│   │   ├── models/
│   │   ├── services/
│   │   ├── tools/
│   │   └── voice/
│   ├── tests/
│   ├── requirements.txt
│   └── ...
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── context/
│   │   └── ...
│   ├── package.json
│   └── ...
│
├── .env.example
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

Ensure the following are installed:

- Python 3.11+
- Node.js 18+
- npm
- Google Gemini API key
- ElevenLabs API key
- Browser with microphone support

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/CareFlow.git
cd CareFlow
```

Replace `YOUR_USERNAME` with your GitHub username and adjust the repository name if needed.

### 2. Configure Environment Variables

Create your environment file using the example:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure the required API keys in `.env`.

```env
GEMINI_API_KEY=your_gemini_api_key
ELEVENLABS_API_KEY=your_elevenlabs_api_key
```

Refer to `.env.example` for the remaining optional configuration.

### 3. Set Up the Backend

Navigate to the backend directory:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Seed the database if required:

```bash
python -m app.database.seed
```

Start the FastAPI server:

```bash
uvicorn app.main:app --reload --port 8000
```

Backend API:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

### 4. Set Up the Frontend

Open a new terminal and navigate to the frontend:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the frontend development server:

```bash
npm run dev
```

Frontend:

```text
http://localhost:5173
```

### 5. Start a Voice Call

1. Open `http://localhost:5173`.
2. Navigate to **Voice Agent**.
3. Click **Start call**.
4. Allow microphone access.
5. Speak naturally with the AI assistant.

---

## Environment Variables

The following environment variables are required for voice functionality.

| Variable | Description |
|---|---|
| `GEMINI_API_KEY` | Google Gemini API key |
| `ELEVENLABS_API_KEY` | ElevenLabs API key |
| `GEMINI_MODEL` | Gemini model used for conversational processing |
| `ELEVENLABS_VOICE_ID` | Voice used for speech synthesis |
| `SLOT_DAYS_AHEAD` | Number of days for which appointment slots are generated |

Additional configuration is available in `.env.example`.

---

## Getting API Keys

### Google Gemini

1. Visit [Google AI Studio](https://aistudio.google.com/apikey).
2. Create an API key.
3. Add it to your `.env` file.

### ElevenLabs

1. Visit [ElevenLabs](https://elevenlabs.io).
2. Create an account.
3. Generate an API key.
4. Enable the required Speech-to-Text and Text-to-Speech permissions if using a restricted key.
5. Add the key to your `.env` file.

Check the current provider pricing, free-tier quotas and model availability before running extended tests.

---

## Database

CareFlow uses SQLite with SQLAlchemy.

The database is created during application startup and populated with fictional doctor data and appointment slots.

The default database location:

```text
backend/careflow.db
```

Appointment slots are generated for the configured upcoming date range.

To reset the demo database, stop the backend and remove the database file. The application can recreate it during startup.

---

## Testing

Run the backend tests:

```bash
cd backend
pytest -v
```

The test suite covers core appointment and backend functionality, including:

- Doctor listing and availability.
- Appointment booking.
- Unavailable slots.
- Duplicate booking prevention.
- Phone verification.
- Booking confirmation.
- Appointment lookup.
- Cancellation validation.
- Appointment cancellation and slot release.
- Dashboard statistics.
- REST API responses.
- Voice-tool safety gates.

Tests use an in-memory database and do not require voice-provider API keys.

### Manual Voice Testing

Voice functionality should also be manually tested for:

- Microphone permissions.
- WebRTC connection establishment.
- Speech recognition.
- Phone number confirmation.
- Gemini tool calling.
- Spoken AI responses.
- Live transcript updates.
- Appointment booking.
- Appointment cancellation.
- Call termination.
- Browser tab closure during an active call.

---

## REST API

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Backend health and voice configuration |
| `GET` | `/api/doctors` | List doctors |
| `GET` | `/api/doctors/{id}` | Get doctor details |
| `GET` | `/api/doctors/{id}/slots` | Get doctor availability |
| `GET` | `/api/appointments` | List appointments |
| `GET` | `/api/appointments/{id}` | Get appointment details |
| `POST` | `/api/appointments` | Create appointment |
| `POST` | `/api/appointments/{id}/cancel` | Cancel appointment |
| `GET` | `/api/dashboard/stats` | Dashboard statistics |
| `POST` | `/api/voice/start` | Start voice session |
| `POST` | `/api/voice/end` | End voice session |
| `POST` | `/api/offer` | WebRTC offer/signalling |
| `PATCH` | `/api/offer` | WebRTC signalling updates |
| `WS` | `/ws/events` | Real-time dashboard events |

---

## Known Limitations

- **Pipecat compatibility:** The voice pipeline is dependent on the installed Pipecat version. Pin and test the dependency versions used for the demo.
- **No local AI fallback:** Gemini and ElevenLabs are the configured providers. Ollama, Whisper and Piper are not integrated.
- **Speech recognition:** The current ElevenLabs STT integration is request-based and does not provide interim transcripts.
- **WebRTC connectivity:** The current implementation uses host candidates without STUN/TURN infrastructure, which limits connectivity across restrictive networks.
- **API quotas:** Provider free-tier limits may affect voice sessions.
- **Rate limiting:** Rate limiting is in-memory and per-process.
- **Connection quality:** The dashboard connection indicator measures API round-trip time rather than WebRTC packet loss.
- **Phone number format:** Phone numbers are expected to be 10 digits in the Indian format. `+91` and a leading `0` are stripped.

---

## Design Goals

CareFlow was built with the following goals:

- Natural voice-based appointment scheduling.
- Real-time interaction and visibility.
- Secure API-key handling.
- Backend-enforced appointment validation.
- Reliable transactional booking operations.
- Modular full-stack architecture.
- Simple and accessible browser-based interaction.

---

## Assignment

**SDE Intern Round 1 — AI Voice Doctor Appointment Booking Assistant**

This project demonstrates a full-stack implementation of a voice-enabled appointment scheduling assistant using AI, speech technologies, WebRTC and backend transactional services.

---

<p align="center">
  <strong>CareFlow</strong><br/>
  AI-powered voice appointment scheduling.
</p>
