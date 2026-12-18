"""Detect platform support in the installed Peyk build.

Do not infer support from package metadata or configuration flags: Bot()
also needs both a capability matrix entry and a concrete client strategy.
"""

from peyk.platform_core.capabilities import CAPABILITY_MATRIX


def supported_platforms():
    """Return platform IDs implemented by the installed Peyk capability matrix."""
    return frozenset(CAPABILITY_MATRIX.platforms)


def is_platform_supported(platform):
    """Return whether the installed Peyk build can construct this platform Bot."""
    return platform in supported_platforms()


def unsupported_platform_message(platform):
    available = ", ".join(sorted(supported_platforms())) or "none"
    return (
        f"پلتفرم «{platform}» در نسخه نصب‌شده Peyk پشتیبانی نمی‌شود. "
        f"پلتفرم‌های قابل استفاده: {available}. "
        "برای فعال‌سازی این پیام‌رسان باید آداپتور مستقل و سازگار اضافه شود."
    )
