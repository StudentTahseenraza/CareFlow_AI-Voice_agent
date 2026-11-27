# Pipeline description (draft — rewrite in your own words before submitting)

The browser opens a WebRTC connection to my FastAPI server using Pipecat's SmallWebRTC transport. For each call the server builds a Pipecat pipeline: microphone audio goes through ElevenLabs speech-to-text, Silero VAD decides when the patient has finished speaking, the text goes to Gemini, and Gemini's reply goes through ElevenLabs text-to-speech back to the browser.

Gemini has five registered tools: the three required ones (`check_doctor_availability`, `book_appointment`, `cancel_appointment`) plus two small helpers that handle the phone number (`set_phone_number`, `confirm_phone_number`). Each tool is a Python function that reads or writes SQLite through the same service layer the REST API uses. Booking flips a slot from available to booked with a single conditional UPDATE and a unique index, so two people can never get the same slot.

Because a prompt alone can't guarantee safe behaviour, the tools enforce the rules: the phone number must be read back and the patient must answer before it counts as confirmed, and bookings and cancellations need a read-back and a second, confirmed call after the patient has spoken again.

Transcript text and tool activity are pushed to the dashboard over a WebSocket, so the appointments table, charts and call screen update live. LLM: Google Gemini free tier.
