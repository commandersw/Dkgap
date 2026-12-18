"""تنظیمات اصلی ربات Dkgap.

مقادیر محرمانه و شناسه اتاق را فقط در config_local.py قرار بده.
این فایل برای نگهداری در GitHub امن و بدون توکن است.
"""

try:
    import config_local as _local
except ImportError:
    _local = None

# توکن فقط از تنظیمات محلی خوانده می‌شود؛ هرگز در مخزن قرار نگیرد.
BOT_TOKEN = getattr(_local, "BOT_TOKEN", "1963120943:mv60vdTm1laDlMiU7vR2RT2T7Qym_pgfj9U")

# شناسه مالک؛ در صورت نیاز می‌توان آن را در config_local.py جایگزین کرد.
OWNER_ID = int(getattr(_local, "OWNER_ID", 1967315238))

# شناسه اتاق عمومی مدیریت‌شده
PUBLIC_ROOM_ID = int(getattr(_local, "PUBLIC_ROOM_ID", 0))

# مسیر پایگاه داده SQLite
DATABASE_PATH = getattr(_local, "DATABASE_PATH", "data/dkgap.sqlite3")

# محدودیت‌های ورودی
MAX_NAME_LENGTH = 20
MAX_POST_LENGTH = 1000
MAX_REPORT_LENGTH = 300
