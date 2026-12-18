from peyk import Bot, F
from keyboards import main_keyboard


def register_main_handlers(bot: Bot, manager):
    @bot.command("start")
    async def start(message):
        user = message.from_user
        if not user:
            return
        await message.answer(
            "سلام! 👋\nبه ربات‌ساز دارکنایت خوش آمدید. 🤖\n\n"
            "ربات بله خودتان را متصل و از داخل همان ربات مدیریت کنید.\n"
            "هر کاربر حداکثر ۲ اسلات ساخت ربات دارد.",
            reply_markup=main_keyboard(),
        )

    @bot.command("panel")
    async def panel(message):
        if message.from_user:
            manager.clear_state(0, str(message.from_user.id))
            await message.answer("منوی اصلی ربات‌ساز", reply_markup=main_keyboard())

    @bot.message(F.text)
    async def text_router(message):
        user = message.from_user
        if not user or message.text is None:
            return
        uid, text = str(user.id), message.text.strip()

        if manager.get_state(0, uid) == "awaiting_token":
            manager.clear_state(0, uid)
            _, result, _ = await manager.register(uid, text)
            await message.answer(result, reply_markup=main_keyboard())
            return

        if text.startswith("/"):
            return

        if text == "➕ افزودن ربات":
            bots = await manager.db.list_bots(uid)
            if len(bots) >= 2:
                await message.answer(
                    "⛔ هر دو اسلات شما پر است. ابتدا یکی از ربات‌هایتان را از پنل همان ربات حذف کنید.",
                    reply_markup=main_keyboard(),
                )
                return
            manager.set_state(0, uid, "awaiting_token")
            await message.answer(
                "توکن ربات بله را از BotFather دریافت و همین‌جا ارسال کنید.\n"
                f"اسلات‌های استفاده‌شده: {len(bots)}/2\n"
                "برای لغو /panel را بزنید."
            )
        elif text == "🤖 ربات‌های من":
            bots = await manager.db.list_bots(uid)
            if not bots:
                await message.answer("هنوز رباتی ثبت نکرده‌اید.", reply_markup=main_keyboard())
                return
            lines = ["🤖 ربات‌های شما:"]
            for item in bots:
                status = "🟢 روشن" if item.is_active else "⚫ خاموش"
                lines.append(f"\n#{item.id} | @{item.username or item.display_name} | {status}")
                if item.username:
                    lines.append(f"https://ble.ir/{item.username}")
            lines.append(f"\nاسلات‌ها: {len(bots)}/2")
            await message.answer("\n".join(lines), reply_markup=main_keyboard())
        elif text == "📖 راهنمای استفاده":
            await message.answer(
                "📖 راهنما\n۱. در BotFather بله ربات بسازید.\n"
                "۲. افزودن ربات را بزنید و توکن را ارسال کنید.\n"
                "۳. پس از تأیید، وارد ربات خود شوید و /start یا /panel را بزنید.\n"
                "۴. مدیریت داخل ربات اختصاصی انجام می‌شود.\n"
                "هر کاربر حداکثر ۲ ربات دارد.",
                reply_markup=main_keyboard(),
            )
        elif text == "🎧 پشتیبانی":
            await message.answer(
                "برای پشتیبانی با مالک ربات‌ساز در ارتباط باشید.",
                reply_markup=main_keyboard(),
            )
