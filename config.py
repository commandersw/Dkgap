import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# توکن ربات مادر بله؛ مقدار را بین کوتیشن‌ها قرار دهید.
MAIN_BOT_TOKEN = ""

# آیدی عددی مالک ربات مادر؛ فقط عدد و بدون کوتیشن.
OWNER_ID = 0

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# کلید رمزنگاری توکن ربات‌های کاربران از فایل .env خوانده می‌شود.
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", "").strip()
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite+aiosqlite:///{(DATA_DIR / 'dkgap.db').as_posix()}",
).strip()
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

MAX_BOTS_PER_USER = 2
TARGET_CONCURRENT_BOTS = 100


def validate_config():
    missing = []
    if not MAIN_BOT_TOKEN.strip():
        missing.append("MAIN_BOT_TOKEN در config.py")
    if not isinstance(OWNER_ID, int) or OWNER_ID <= 0:
        missing.append("OWNER_ID در config.py (آیدی عددی مالک)")
    if not ENCRYPTION_KEY:
        missing.append("ENCRYPTION_KEY در فایل .env")
    if missing:
        raise RuntimeError(
            "تنظیمات ناقص است:\n- "
            + "\n- ".join(missing)
            + "\nابتدا موارد بالا را تکمیل کنید."
        )
