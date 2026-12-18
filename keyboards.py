from peyk.keyboard import ReplyKeyboardBuilder

def main_keyboard():
    return (ReplyKeyboardBuilder(resize_keyboard=True, is_persistent=True)
        .button(text="➕ افزودن ربات").button(text="🤖 ربات‌های من").row()
        .button(text="📖 راهنمای استفاده").button(text="🎧 پشتیبانی").as_markup())

def owner_keyboard():
    return (ReplyKeyboardBuilder(resize_keyboard=True, is_persistent=True)
        .button(text="⚙️ مدیریت ربات").button(text="📊 آمار اعضا").row()
        .button(text="📢 ارسال همگانی").button(text="🗑️ حذف ربات").as_markup())
