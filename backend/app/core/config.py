"""Environment-driven configuration. Secrets live only on the backend."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(_ROOT / ".env")
load_dotenv()  # also honour a .env in the working directory


@dataclass(frozen=True)
class Settings:
    database_url: str
    frontend_url: str
    backend_url: str
    timezone: str
    gemini_api_key: str
    gemini_model: str
    elevenlabs_api_key: str
    elevenlabs_stt_model: str
    elevenlabs_tts_model: str
    elevenlabs_voice_id: str
    voice_provider: str
    llm_provider: str
    slot_days_ahead: int
    log_level: str

    def missing_voice_keys(self) -> list[str]:
        missing = []
        if not self.gemini_api_key:
            missing.append("GEMINI_API_KEY")
        if not self.elevenlabs_api_key:
            missing.append("ELEVENLABS_API_KEY")
        return missing


@lru_cache
def get_settings() -> Settings:
    e = os.getenv
    return Settings(
        database_url=e("DATABASE_URL", "sqlite:///./careflow.db"),
        frontend_url=e("FRONTEND_URL", "http://localhost:5173"),
        backend_url=e("BACKEND_URL", "http://localhost:8000"),
        timezone=e("TIMEZONE", "Asia/Kolkata"),
        gemini_api_key=e("GEMINI_API_KEY", ""),
        gemini_model=e("GEMINI_MODEL", "gemini-2.5-flash"),
        elevenlabs_api_key=e("ELEVENLABS_API_KEY", ""),
        elevenlabs_stt_model=e("ELEVENLABS_STT_MODEL", "scribe_v2"),
        elevenlabs_tts_model=e("ELEVENLABS_TTS_MODEL", "eleven_flash_v2_5"),
        elevenlabs_voice_id=e("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM"),
        voice_provider=e("VOICE_PROVIDER", "elevenlabs").lower(),
        llm_provider=e("LLM_PROVIDER", "gemini").lower(),
        slot_days_ahead=int(e("SLOT_DAYS_AHEAD", "14")),
        log_level=e("LOG_LEVEL", "INFO").upper(),
    )
