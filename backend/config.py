"""Environment-backed application configuration for PulseLine."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
ENV_FILE = PROJECT_DIR / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=False)
configured_database_path = Path(
    os.getenv("DATABASE_PATH", str(PROJECT_DIR / "instance" / "pulseline.sqlite3"))
)
if not configured_database_path.is_absolute():
    configured_database_path = PROJECT_DIR / configured_database_path


class Config:
    ENV_FILE = str(ENV_FILE)
    SECRET_KEY = os.getenv("SECRET_KEY") or os.getenv(
        "FLASK_SECRET_KEY", "pulseline-local-development-key-change-before-deployment"
    )
    PORT = int(os.getenv("PORT", "5000"))
    DATABASE_PATH = str(configured_database_path.resolve())
    DEBUG = os.getenv("FLASK_DEBUG", "false").strip().lower() in {"1", "true", "yes"}
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
    GNANI_WEBHOOK_SECRET = os.getenv("GNANI_WEBHOOK_SECRET", "")
    GNANI_WEBHOOK_DEV_BYPASS = os.getenv("GNANI_WEBHOOK_DEV_BYPASS", "false").strip().lower() in {"1", "true", "yes", "on"}
    GNANI_STT_API_KEY = os.getenv("GNANI_STT_API_KEY", "")
    GNANI_STT_URL = os.getenv(
        "GNANI_STT_URL",
        os.getenv("GNANI_BASE_URL", "https://api.vachana.ai").rstrip("/") + "/stt/v3",
    )
    ELEVENLABS_WEBHOOK_SECRET = os.getenv("ELEVENLABS_WEBHOOK_SECRET", "")
    ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
    ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "")
    ELEVENLABS_VOICE_ID_BN = os.getenv("ELEVENLABS_VOICE_ID_BN", "")
    ELEVENLABS_VOICE_ID_HI = os.getenv("ELEVENLABS_VOICE_ID_HI", "")
    ELEVENLABS_VOICE_ID_EN = os.getenv("ELEVENLABS_VOICE_ID_EN", "")
    ELEVENLABS_MODEL_ID = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
    ELEVENLABS_OUTPUT_FORMAT = os.getenv("ELEVENLABS_OUTPUT_FORMAT", "mp3_44100_128")
    LLM_FALLBACK_URL = os.getenv("LLM_FALLBACK_URL", "")
    LLM_FALLBACK_API_KEY = os.getenv("LLM_FALLBACK_API_KEY", "")
    LLM_PRIMARY_URL = os.getenv("LLM_PRIMARY_URL", "")
    LLM_PRIMARY_API_KEY = os.getenv("LLM_PRIMARY_API_KEY", "")
    LLM_PRIMARY_MODEL = os.getenv("LLM_PRIMARY_MODEL", "")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    GNANI_BASE_URL = os.getenv("GNANI_BASE_URL", "https://api.vachana.ai")
    GNANI_API_KEY = os.getenv("GNANI_API_KEY", os.getenv("GNANI_STT_API_KEY", ""))
    PILOT_HELPLINE = os.getenv("PILOT_HELPLINE", "")
    DEMO_MODE = os.getenv("DEMO_MODE", "false").strip().lower() in {"1", "true", "yes"}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").strip().lower() in {
        "1", "true", "yes", "on"
    }
    MAX_CONTENT_LENGTH = 1024 * 1024
