"""تنظیمات عمومی Dkgap؛ اطلاعات محرمانه در config_local.py قرار می‌گیرند."""
try:
    import config_local as _local
except ImportError:
    _local = None

BOT_TOKEN = getattr(_local, "BOT_TOKEN", "")
OWNER_ID = int(getattr(_local, "OWNER_ID", 0))
PUBLIC_ROOM_ID = int(getattr(_local, "PUBLIC_ROOM_ID", 0))
DATABASE_PATH = getattr(_local, "DATABASE_PATH", "data/dkgap.sqlite3")

MAX_NAME_LENGTH = 20
MAX_POST_LENGTH = 1000
MAX_REPORT_LENGTH = 300
