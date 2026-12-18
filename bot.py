"""Dkgap — moderated public discussion board for Bale."""
from bale import Bot, Message, MenuKeyboardMarkup, MenuKeyboardButton

import database
from config import (
    BOT_TOKEN,
    OWNER_ID,
    PUBLIC_ROOM_ID,
    MAX_NAME_LENGTH,
    MAX_POST_LENGTH,
    MAX_REPORT_LENGTH,
)

MENU = MenuKeyboardMarkup()
MENU.add(MenuKeyboardButton("پروفایل من"))
MENU.add(MenuKeyboardButton("ارسال به اتاق گفتگو"))
MENU.add(MenuKeyboardButton("پشتیبانی"))

bot = Bot(token=BOT_TOKEN)
waiting_for = {}
report_targets = {}


def main_menu():
    return MENU


async def notify_owner(text: str):
    if OWNER_ID:
        await bot.send_message(OWNER_ID, text)


@bot.event
async def on_ready():
    print("Dkgap bot is ready.")


@bot.event
async def on_message(message: Message):
    user_id = int(message.author.id)
    text = (message.content or "").strip()

    if text == "/start":
        if database.is_banned(user_id) and user_id != OWNER_ID:
            await message.reply("دسترسی این حساب به ربات محدود شده است.")
            return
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
                f"(حداکثر {MAX_NAME_LENGTH} نویسه)\n"
                "هیچ اطلاعات شخصی مثل شماره، آدرس یا رمز عبور نفرست."
            )
        return

    if user_id != OWNER_ID and database.is_banned(user_id):
        await message.reply("دسترسی این حساب به ربات محدود شده است.")
        return

    if text == "/cancel":
        waiting_for.pop(user_id, None)
        report_targets.pop(user_id, None)
        await message.reply("عملیات لغو شد.", components=main_menu())
        return

    # Owner moderation commands
    if user_id == OWNER_ID and text.startswith("/pending"):
        posts = database.list_pending_posts()
        if not posts:
            await message.reply("در صف بررسی، پست جدیدی وجود ندارد.")
        else:
            lines = ["📝 پست‌های در انتظار بررسی:"]
            for post in posts:
                lines.append(
                    f"#{post['id']} | کاربر {post['user_id']}\n{post['body'][:350]}"
                )
            lines.append("\nتأیید: /approve شماره\nرد: /reject شماره")
            await message.reply("\n\n".join(lines))
        return

    if user_id == OWNER_ID and text.startswith("/approve "):
        parts = text.split(maxsplit=1)
        try:
            post_id = int(parts[1])
        except (IndexError, ValueError):
            await message.reply("فرمت: /approve شماره_پست")
            return
        post = database.get_post(post_id)
        if not post or post["status"] != "pending":
            await message.reply("این پست وجود ندارد یا قبلاً بررسی شده است.")
            return
        if not PUBLIC_ROOM_ID:
            await message.reply(
                "شناسه گروه عمومی تنظیم نشده است. مقدار PUBLIC_ROOM_ID را "
                "در config_local.py وارد کن و ربات را دوباره اجرا کن."
            )
            return
        try:
            await bot.send_message(
                PUBLIC_ROOM_ID,
                f"💬 گفت‌وگوی Dkgap | پست #{post_id}\n"
                f"👤 {post['user_id']}\n\n{post['body']}",
            )
        except Exception as exc:
            await message.reply(f"ارسال به اتاق ناموفق بود: {exc}")
            return
        database.review_post(post_id, "approved")
        await bot.send_message(
            int(post["user_id"]),
            f"✅ پست #{post_id} پس از بررسی در اتاق گفتگو منتشر شد.",
        )
        await message.reply(f"پست #{post_id} منتشر شد.")
        return

    if user_id == OWNER_ID and text.startswith("/reject "):
        parts = text.split(maxsplit=1)
        try:
            post_id = int(parts[1])
        except (IndexError, ValueError):
            await message.reply("فرمت: /reject شماره_پست")
            return
        post = database.get_post(post_id)
        if not post or not database.review_post(post_id, "rejected"):
            await message.reply("پست پیدا نشد یا قبلاً بررسی شده است.")
            return
        await bot.send_message(
            int(post["user_id"]),
            f"ℹ️ پست #{post_id} پس از بررسی برای انتشار تأیید نشد.",
        )
        await message.reply(f"پست #{post_id} رد شد.")
        return

    if user_id == OWNER_ID and text.startswith("/reports"):
        reports = database.list_open_reports()
        if not reports:
            await message.reply("گزارش بازی وجود ندارد.")
        else:
            lines = ["🚩 گزارش‌های باز:"]
            for report in reports:
                lines.append(
                    f"#{report['id']} | پست #{report['post_id']} | "
                    f"گزارش‌دهنده {report['reporter_id']}\n{report['reason']}"
                )
            lines.append("\nبرای محدودکردن حساب: /ban شناسه_کاربر")
            await message.reply("\n\n".join(lines))
        return

    if user_id == OWNER_ID and (text.startswith("/ban ") or text.startswith("/unban ")):
        parts = text.split()
        if len(parts) != 2:
            await message.reply("فرمت: /ban شناسه_کاربر یا /unban شناسه_کاربر")
            return
        try:
            target_id = int(parts[1])
        except ValueError:
            await message.reply("شناسه کاربر معتبر نیست.")
            return
        if target_id == OWNER_ID:
            await message.reply("محدودکردن مالک امکان‌پذیر نیست.")
            return
        database.set_banned(target_id, text.startswith("/ban "))
        state = "محدود شد" if text.startswith("/ban ") else "رفع محدودیت شد"
        await message.reply(f"حساب {target_id} {state}.")
        return

    if text.startswith("/report "):
        parts = text.split(maxsplit=1)
        try:
            post_id = int(parts[1])
        except (IndexError, ValueError):
            await message.reply("فرمت گزارش: /report شماره_پست")
            return
        if not database.get_post(post_id):
            await message.reply("پستی با این شماره پیدا نشد.")
            return
        waiting_for[user_id] = "report"
        report_targets[user_id] = post_id
        await message.reply("دلیل گزارش را کوتاه بنویس. برای لغو /cancel")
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
        await notify_owner(
            f"🎫 تیکت جدید #{ticket_id}\nکاربر: {user_id}\n\n{text}\n\n"
            f"برای پاسخ: /reply {ticket_id} متن پاسخ"
        )
        return

    if waiting_for.get(user_id) == "post":
        if not text or len(text) > MAX_POST_LENGTH:
            await message.reply(
                f"متن باید بین ۱ تا {MAX_POST_LENGTH} نویسه باشد."
            )
            return
        post_id = database.create_post(user_id, text)
        waiting_for.pop(user_id, None)
        await message.reply(
            f"پستت با شماره #{post_id} ثبت شد و قبل از انتشار توسط مدیر بررسی می‌شه.\n"
            "اطلاعات تماس، آدرس، شماره تلفن یا اطلاعات خصوصی دیگران را منتشر نکن.",
            components=main_menu(),
        )
        await notify_owner(
            f"📝 پست جدید برای بررسی | #{post_id}\nکاربر: {user_id}\n\n"
            f"{text}\n\nبرای بررسی: /pending"
        )
        return

    if waiting_for.get(user_id) == "report":
        if not text or len(text) > MAX_REPORT_LENGTH:
            await message.reply(
                f"دلیل گزارش باید بین ۱ تا {MAX_REPORT_LENGTH} نویسه باشد."
            )
            return
        post_id = report_targets.pop(user_id, None)
        waiting_for.pop(user_id, None)
        if not post_id or not database.get_post(post_id):
            await message.reply("پست موردنظر پیدا نشد. دوباره /report را اجرا کن.")
            return
        report_id = database.create_report(user_id, post_id, text)
        await message.reply(
            f"گزارش #{report_id} ثبت شد. ممنون که به امن‌ترشدن اتاق کمک می‌کنی.",
            components=main_menu(),
        )
        await notify_owner(
            f"🚩 گزارش جدید #{report_id}\nپست: #{post_id}\n"
            f"گزارش‌دهنده: {user_id}\nدلیل: {text}"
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

    if text == "ارسال به اتاق گفتگو":
        waiting_for[user_id] = "post"
        await message.reply(
            "موضوع یا پیام عمومی‌ات رو بنویس.\n"
            "هر پیام قبل از انتشار توسط مدیر بررسی می‌شه؛ "
            "چت خصوصی یا اتصال ناشناس بین افراد وجود نداره.\n"
            "برای لغو /cancel رو بفرست."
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
        raise RuntimeError(
            "توکن را در فایل محلی config_local.py وارد کن؛ config.py را ویرایش نکن."
        )
    database.init_db()
    bot.run()


if __name__ == "__main__":
    run()
