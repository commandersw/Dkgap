from peyk.keyboard import ReplyKeyboardBuilder


def _build_keyboard(rows):
    """Build a reply keyboard using Peyk 1.0.0's public builder API."""
    keyboard = ReplyKeyboardBuilder()
    row_sizes = []

    for row in rows:
        labels = list(row)
        if not labels:
            continue
        for label in labels:
            keyboard.button(text=label)
        row_sizes.append(len(labels))

    if row_sizes:
        keyboard.adjust(*row_sizes)

    return keyboard.as_markup(resize_keyboard=True, is_persistent=True)


def main_keyboard():
    return _build_keyboard([
        ("➕ افزودن ربات", "🤖 ربات‌های من"),
        ("📖 راهنمای استفاده", "🎧 پشتیبانی"),
    ])


def owner_keyboard():
    return _build_keyboard([
        ("⚙️ مدیریت ربات", "📊 آمار اعضا"),
        ("📢 ارسال همگانی", "🗑️ حذف ربات"),
    ])


def cancel_keyboard():
    return _build_keyboard([
        ("انصراف",),
    ])


def confirm_delete_keyboard():
    return _build_keyboard([
        ("تأیید حذف", "انصراف"),
    ])
