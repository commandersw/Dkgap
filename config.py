import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

MAIN_BOT_TOKEN = os.getenv("MAIN_BOT_TOKEN", "").strip()
OWNER_ID = os.getenv("OWNER_ID", "").strip()
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", "").strip()
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite+aiosqlite:///{(DATA_DIR / 'dkgap.db').as_posix()}").strip()
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
MAX_BOTS_PER_USER = 2
TARGET_CONCURRENT_BOTS = 100

def validate_config():
    missing = []
    if not MAIN_BOT_TOKEN: missing.append("MAIN_BOT_TOKEN")
    if not OWNER_ID or not OWNER_ID.isdigit(): missing.append("OWNER_ID (numeric Bale user ID)")
    if not ENCRYPTION_KEY: missing.append("ENCRYPTION_KEY")
    if missing:
        raise RuntimeError("تنظیمات ناقص است: " + ", ".join(missing) + "\nفایل .env را طبق README تکمیل کنید.")
