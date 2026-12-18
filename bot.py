"""Dkgap — privacy-conscious Bale bot starter."""
from bale import Bot, Message, MenuKeyboardMarkup, MenuKeyboardButton

import database
from config import BOT_TOKEN, OWNER_ID, MAX_NAME_LENGTH

MENU = MenuKeyboardMarkup()
MENU.add(MenuKeyboardButton("پروفایل من"))
MENU.add(MenuKeyboardButton("گفتگوی گروهی"))
MENU.add(MenuKeyboardButton("پشتیبانی"))

bot = Bot(token=BOT_TOKEN)
waiting_for = {}


def main_menu():
    return MENU


@bot.event
async def on_ready():
    print("Dkgap bot is ready.")


@bot.event
async def on_message(message: Message):
    user_id = int(message.author.id)
    text = (message.content or "").strip()

    if text == "/start":
        user = database.get_user(user_id)
        if user and user["display_name"]:
            await message.reply(
                f"سلام {user['display_name']}! خوش برگشتی 🌱",
                components=main_menu(),
            )
        else:
            waiting_for[user_id] = "name"
            await message.reply(
                "سلام! به Dkgap خوش اومدی.\n"
                "برای ساخت پروفایل، یک نام نمایشی وارد کن. "
                f"(حداکثر {MAX_NAME_LENGTH} نویسه)"
            )
        return

    if text == "/cancel":
        waiting_for.pop(user_id, None)
        await message.reply("عملیات لغو شد.", components=main_menu())
        return

    if waiting_for.get(user_id) == "name":
        if not text or len(text) > MAX_NAME_LENGTH:
            await message.reply(
                f"نام باید بین ۱ تا {MAX_NAME_LENGTH} نویسه باشد."
            )
            return
        database.save_name(user_id, text)
        waiting_for.pop(user_id, None)
        await message.reply(
            f"تبریک {text}! پروفایل پایه‌ات ساخته شد. 🎉",
            components=main_menu(),
        )
        return

    if waiting_for.get(user_id) == "support":
        if not text:
            await message.reply("لطفاً متن پیام پشتیبانی را بفرست.")
            return
        ticket_id = database.create_ticket(user_id, text)
        waiting_for.pop(user_id, None)
        await message.reply(
            f"پیامت با شماره #{ticket_id} برای پشتیبانی ثبت شد. "
            "پاسخ از همین ربات برات ارسال می‌شه.",
            components=main_menu(),
        )
        if OWNER_ID:
            await bot.send_message(
                OWNER_ID,
                f"🎫 تیکت جدید #{ticket_id}\n"
                f"کاربر: {user_id}\n\n{text}\n\n"
                f"برای پاسخ: /reply {ticket_id} متن پاسخ",
            )
        return

    if text == "پروفایل من":
        user = database.get_user(user_id)
        if not user:
            await message.reply("اول /start رو بزن تا پروفایلت ساخته بشه.")
            return
        await message.reply(
            f"👤 پروفایل شما\nنام نمایشی: {user['display_name']}",
            components=main_menu(),
        )
        return

    if text == "پشتیبانی":
        waiting_for[user_id] = "support"
        await message.reply(
            "پیامت رو بنویس تا به‌صورت تیکت برای پشتیبانی ارسال بشه. "
            "برای لغو، /cancel رو بفرست."
        )
        return

    if text == "گفتگوی گروهی":
        await message.reply(
            "بخش گفتگوی گروهی در نسخه بعدی، به‌شکل اتاق‌های موضوعی "
            "با مدیریت و گزارش تخلف پیاده‌سازی می‌شه.",
            components=main_menu(),
        )
        return

    if text.startswith("/reply ") and user_id == OWNER_ID:
        parts = text.split(maxsplit=2)
        if len(parts) < 3:
            await message.reply("فرمت: /reply شماره_تیکت متن_پاسخ")
            return
        try:
            ticket_id = int(parts[1])
        except ValueError:
            await message.reply("شماره تیکت معتبر نیست.")
            return
        ticket = database.get_ticket(ticket_id)
        if not ticket:
            await message.reply("تیکتی با این شماره پیدا نشد.")
            return
        await bot.send_message(
            int(ticket["user_id"]),
            f"📩 پاسخ پشتیبانی به تیکت #{ticket_id}:\n\n{parts[2]}",
        )
        await message.reply("پاسخ برای کاربر ارسال شد.")
        return


def run():
    if not BOT_TOKEN:
        raise RuntimeError("توکن ربات را در config.py وارد کن.")
    database.init_db()
    bot.run()


if __name__ == "__main__":
    run()
