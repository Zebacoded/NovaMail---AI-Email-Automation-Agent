import os
from dotenv import load_dotenv

# Load key=value pairs from config/.env or .env
load_dotenv()
_config_env = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", ".env")
if os.path.exists(_config_env):
    load_dotenv(_config_env)


# =============================================================================
# AI MODEL CONFIGURATION
# =============================================================================

AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini")

# --- Gemini Settings ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# --- Groq Settings ---
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


# =============================================================================
# AI GENERATION SETTINGS
# =============================================================================

MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "2048"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
JSON_RETRY_LIMIT = int(os.getenv("JSON_RETRY_LIMIT", "3"))
DEFAULT_VARIANT_COUNT = int(os.getenv("DEFAULT_VARIANT_COUNT", "3"))


# =============================================================================
# LIVE DATASET CONFIGURATION
# =============================================================================

DATASET_SIZE = int(os.getenv("DATASET_SIZE", "1000"))
FETCH_BATCH_SIZE = int(os.getenv("FETCH_BATCH_SIZE", "100"))
DATASET_REFRESH_INTERVAL = int(os.getenv("DATASET_REFRESH_INTERVAL", "5"))

RANDOM_USER_API = "https://randomuser.me/api/"
OPEN_METEO_API = "https://api.open-meteo.com/v1/forecast"


# =============================================================================
# EMAIL SERVICE CONFIGURATION (SMTP Delivery Engine)
# =============================================================================

EMAIL_STUB_MODE = os.getenv("EMAIL_STUB_MODE", "true").lower() == "true"
EMAIL_SERVICE = os.getenv("EMAIL_SERVICE", "smtp")

# SMTP Credentials
SMTP_HOST = os.getenv("SMTP_HOST", os.getenv("SMTP_SERVER", "smtp.gmail.com"))
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", os.getenv("SMTP_USERNAME", ""))
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() == "true"

# SendGrid & Mailgun 
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
MAILGUN_API_KEY = os.getenv("MAILGUN_API_KEY", "")
MAILGUN_DOMAIN = os.getenv("MAILGUN_DOMAIN", "")

# Sender Info
FROM_EMAIL = os.getenv("FROM_EMAIL", os.getenv("SENDER_EMAIL", SMTP_USER or "campaigns@yourbrand.com"))
FROM_NAME = os.getenv("FROM_NAME", "NovaMail AI Agent")


# =============================================================================
# SERVER CONFIGURATION
# =============================================================================

SERVER_HOST = os.getenv("SERVER_HOST", "0.0.0.0")
SERVER_PORT = int(os.getenv("SERVER_PORT", "8000"))


# =============================================================================
# VALIDATION
# =============================================================================

def validate_config():
    """Validates configuration at server startup."""
    errors = []

    if AI_PROVIDER == "gemini" and not GEMINI_API_KEY:
        errors.append("GEMINI_API_KEY is missing! Get a free key at https://aistudio.google.com/app/apikey")

    if AI_PROVIDER == "groq" and not GROQ_API_KEY:
        errors.append("GROQ_API_KEY is missing! Get a free key at https://console.groq.com/keys")

    if errors:
        print("\n" + "="*60)
        print("CONFIGURATION WARNING -- Missing recommended keys:")
        for e in errors:
            print(f"  [WARNING] {e}")
        print("="*60 + "\n")

    print(f"[OK] Config loaded -- Provider: {AI_PROVIDER.upper()} | Email Engine: {EMAIL_SERVICE.upper()}")