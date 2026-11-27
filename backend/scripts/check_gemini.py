"""Find a Gemini model that actually answers for your API key.

Run from the backend folder:   python scripts/check_gemini.py
Optional: python scripts/check_gemini.py gemini-3.6-flash gemini-3.5-flash-lite

Prints model names, latency and a short error class only. It never prints your key.
"""
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
load_dotenv()

key = os.getenv("GEMINI_API_KEY", "")
if not key:
    sys.exit("GEMINI_API_KEY is not set in .env")

TIMEOUT_MS = 15000
client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))

if len(sys.argv) > 1:
    candidates = sys.argv[1:]
else:
    candidates = [os.getenv("GEMINI_MODEL", "")]
    try:
        for m in client.models.list():
            name = (m.name or "").removeprefix("models/")
            actions = getattr(m, "supported_actions", None) or []
            if "flash" in name and "generateContent" in actions and name not in candidates:
                candidates.append(name)
    except Exception as e:  # listing is optional
        print(f"(could not list models: {type(e).__name__})")
    candidates = [c for c in candidates if c][:8]

print(f"Testing {len(candidates)} model(s), {TIMEOUT_MS // 1000}s timeout each\n")
for name in candidates:
    t0 = time.perf_counter()
    try:
        r = client.models.generate_content(model=name, contents="Say hello in five words.")
        ms = (time.perf_counter() - t0) * 1000
        print(f"OK     {name:<34} {ms:6.0f} ms   -> {(r.text or '').strip()[:40]!r}")
    except Exception as e:
        ms = (time.perf_counter() - t0) * 1000
        msg = str(e).replace("\n", " ")[:110]
        print(f"FAIL   {name:<34} {ms:6.0f} ms   {type(e).__name__}: {msg}")

print("\nPick an OK model with low latency, put it in .env as GEMINI_MODEL=..., restart the backend.")