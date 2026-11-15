import os
from dotenv import load_dotenv

# Load variables from .env file explicitly (override=True so an edited .env
# always wins over a stale variable left in the shell environment)
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(env_path, override=True)

class Config:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    if GEMINI_API_KEY:
        # A GOOGLE_API_KEY set elsewhere on the machine would make the SDK warn and could
        # shadow this project's key; ignore it inside this process only.
        os.environ.pop("GOOGLE_API_KEY", None)
    PORT = int(os.getenv("PORT", 5000))
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = FLASK_ENV == "development"

    # Model configuration (IDs checked against the Gemini model list, Nov 2026).
    # gemini-3.6-flash is the default because gemini-3.8-flash did not respond within
    # 90 s on this project's free-tier key (15 Nov 2026), while 3.6-flash answered in ~2.5 s.
    # Override from .env with GEMINI_MODEL / GEMINI_FALLBACK_MODELS (comma-separated).
    DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash").strip()
    FALLBACK_MODELS = [
        m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite,gemini-3.1-flash-lite").split(",")
        if m.strip()
    ]
    # Approximate fixed exchange rate used when the user picks USD (all cost tools use INR rates).
    USD_TO_INR = float(os.getenv("USD_TO_INR", 85))

    # Max seconds to wait for one Gemini reply before moving to the next model.
    GEMINI_TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", 45))
