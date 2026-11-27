class ServiceError(Exception):
    """A business-rule failure that is safe to show to the caller (and to the LLM)."""

    STATUS = {
        "slot_not_found": 404,
        "appointment_not_found": 404,
        "doctor_not_found": 404,
        "slot_unavailable": 409,
        "already_cancelled": 409,
        "phone_mismatch": 403,
    }

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

    @property
    def http_status(self) -> int:
        return self.STATUS.get(self.code, 400)
