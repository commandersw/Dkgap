from peyk.keyboard import ReplyKeyboardBuilder


def main_keyboard():
    keyboard = ReplyKeyboardBuilder(resize_keyboard=True, is_persistent=True)
    keyboard.button(text="➕ افزودن ربات")
    keyboard.button(text="🤖 ربات‌های من")
    keyboard.row()
    keyboard.button(text="📖 راهنمای استفاده")
    keyboard.button(text="🎧 پشتیبانی")
    return keyboard.as_markup()


def owner_keyboard():
    keyboard = ReplyKeyboardBuilder(resize_keyboard=True, is_persistent=True)
    keyboard.button(text="⚙️ مدیریت ربات")
    keyboard.button(text="📊 آمار اعضا")
    keyboard.row()
    keyboard.button(text="📢 ارسال همگانی")
    keyboard.button(text="🗑️ حذف ربات")
    return keyboard.as_markup()


def cancel_keyboard():
    keyboard = ReplyKeyboardBuilder(resize_keyboard=True, is_persistent=True)
    keyboard.button(text="انصراف")
    return keyboard.as_markup()


def confirm_delete_keyboard():
    keyboard = ReplyKeyboardBuilder(resize_keyboard=True, is_persistent=True)
    keyboard.button(text="تأیید حذف")
    keyboard.button(text="انصراف")
    return keyboard.as_markup()
