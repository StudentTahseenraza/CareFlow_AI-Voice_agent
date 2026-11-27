"""Tool schemas shown to the LLM. Names match the assignment exactly."""

TOOL_DEFINITIONS = [
    {
        "name": "set_phone_number",
        "description": (
            "Record the phone number the patient just spoke. Call this as soon as the patient gives "
            "a number. It returns the digits to read back, one at a time, for confirmation."
        ),
        "properties": {
            "phone_number": {"type": "string", "description": "The 10 digits the patient said, digits only."}
        },
        "required": ["phone_number"],
    },
    {
        "name": "confirm_phone_number",
        "description": (
            "Call after reading the number back AND hearing the patient's answer. confirmed=true only if "
            "they said the number is correct; confirmed=false if they said it is wrong."
        ),
        "properties": {"confirmed": {"type": "boolean"}},
        "required": ["confirmed"],
    },
    {
        "name": "check_doctor_availability",
        "description": (
            "Look up real open appointment slots. Returns at most 3 options. Use offset=3 for the next "
            "options if the patient wants more. Never state availability without calling this."
        ),
        "properties": {
            "speciality": {"type": "string", "description": "e.g. Cardiology, Dermatology, ENT."},
            "doctor_name": {"type": "string", "description": "Doctor's name if the patient asked for one."},
            "appointment_date": {"type": "string", "description": "YYYY-MM-DD, or 'today' / 'tomorrow'."},
            "offset": {"type": "integer", "description": "Skip this many options (for 'show more')."},
        },
        "required": [],
    },
    {
        "name": "book_appointment",
        "description": (
            "Book a slot returned by check_doctor_availability. First call with confirmation=false: it "
            "returns the details to read back. After the patient clearly says yes, call again with "
            "confirmation=true. Only report success if the result says success=true."
        ),
        "properties": {
            "phone_number": {"type": "string", "description": "The confirmed phone number."},
            "doctor_id": {"type": "integer"},
            "slot_id": {"type": "integer"},
            "appointment_date": {"type": "string", "description": "YYYY-MM-DD of the slot."},
            "confirmation": {"type": "boolean", "description": "true only after explicit patient approval."},
        },
        "required": ["phone_number", "doctor_id", "slot_id", "appointment_date", "confirmation"],
    },
    {
        "name": "cancel_appointment",
        "description": (
            "Cancel an existing appointment. Call with confirmation=false (and no appointment_id) to list "
            "the patient's upcoming appointments. Once they pick one, call with appointment_id and "
            "confirmation=false to get details to read back. After they clearly confirm, call with "
            "confirmation=true. Only report success if the result says success=true."
        ),
        "properties": {
            "phone_number": {"type": "string", "description": "The confirmed phone number."},
            "appointment_id": {"type": "integer"},
            "confirmation": {"type": "boolean", "description": "true only after explicit patient confirmation."},
        },
        "required": ["phone_number", "confirmation"],
    },
]
