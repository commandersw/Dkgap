from peyk import Bot, F

from config import PLATFORM_LABELS
from keyboards import main_keyboard, platform_keyboard


PLATFORM_BUTTONS = {
    "🟡 بله": "bale",
    "✈️ تلگرام": "telegram",
    "🟣 روبیکا": "rubika",
    "🟢 سروش‌پلاس": "splus",
}


def register_main_handlers(bot: Bot, manager, state_key: str):
    @bot.command("start")
    async def start(message):
        user = message.from_user
        if not user:
            return
        await message.answer(
            "سلام! 👋\n"
            "به ربات‌ساز دارکنایت خوش آمدید. 🤖\n\n"
            "می‌توانی ربات اختصاصی خودت را در بله، تلگرام، روبیکا یا سروش‌پلاس بسازی.\n"
            "هر کاربر حداکثر ۲ ربات می‌تواند داشته باشد.",
            reply_markup=main_keyboard(),
        )

    @bot.command("panel")
    async def panel(message):
        if message.from_user:
            manager.clear_state(state_key, str(message.from_user.id))
            await message.answer(
                "منوی اصلی ربات‌ساز",
                reply_markup=main_keyboard(),
            )

    @bot.message(F.text)
    async def text_router(message):
        user = message.from_user
        if not user or message.text is None:
            return

        uid = str(user.id)
        text = message.text.strip()
        state = manager.get_state(state_key, uid)

        # Commands such as /panel must never be mistaken for bot tokens.
        if text.startswith("/"):
            return

        if state == "awaiting_platform":
            if text == "انصراف":
                manager.clear_state(state_key, uid)
                await message.answer(
                    "افزودن ربات لغو شد.",
                    reply_markup=main_keyboard(),
                )
                return

            selected_platform = PLATFORM_BUTTONS.get(text)
            if not selected_platform:
                await message.answer(
                    "لطفاً یکی از پلتفرم‌های نمایش‌داده‌شده را انتخاب کن.",
                    reply_markup=platform_keyboard(),
                )
                return

            manager.set_state(
                state_key,
                uid,
                f"awaiting_token:{selected_platform}",
            )
            label = PLATFORM_LABELS[selected_platform]
            await message.answer(
                f"توکن ربات {label} را ارسال کن.\n"
                "برای لغو، /panel را بزن.\n\n"
                "توکن را فقط در همین گفت‌وگوی خصوصی با ربات مادر ارسال کن."
            )
            return

        if state and state.startswith("awaiting_token:"):
            selected_platform = state.split(":", 1)[1]
            manager.clear_state(state_key, uid)
            ok, result, _ = await manager.register(
                uid,
                text,
                selected_platform,
            )
            await message.answer(result, reply_markup=main_keyboard())
            return

        if text == "➕ افزودن ربات":
            bots = await manager.db.list_bots(uid)
            if len(bots) >= 2:
                await message.answer(
                    "⛔ هر دو اسلات شما پر است. ابتدا یکی از ربات‌هایت را از پنل همان ربات حذف کن.",
                    reply_markup=main_keyboard(),
                )
                return

            manager.set_state(state_key, uid, "awaiting_platform")
            await message.answer(
                f"پلتفرم ربات جدید را انتخاب کن.\nاسلات‌های استفاده‌شده: {len(bots)}/2",
                reply_markup=platform_keyboard(),
            )

        elif text == "🤖 ربات‌های من":
            bots = await manager.db.list_bots(uid)
            if not bots:
                await message.answer(
                    "هنوز رباتی ثبت نکرده‌ای.",
                    reply_markup=main_keyboard(),
                )
                return

            lines = ["🤖 ربات‌های شما:"]
            for item in bots:
                platform = getattr(item, "platform", "bale") or "bale"
                label = PLATFORM_LABELS.get(platform, platform)
                status = "🟢 روشن" if item.is_active else "⚫ خاموش"
                lines.append(
                    f"\n#{item.id} | {label} | "
                    f"@{item.username or item.display_name} | {status}"
                )
                if item.username and platform == "bale":
                    lines.append(f"https://ble.ir/{item.username}")
                elif item.username and platform == "telegram":
                    lines.append(f"https://t.me/{item.username}")

            lines.append(f"\nاسلات‌ها: {len(bots)}/2")
            await message.answer(
                "\n".join(lines),
                reply_markup=main_keyboard(),
            )

        elif text == "📖 راهنمای استفاده":
            await message.answer(
                "📖 راهنمای استفاده\n"
                "۱. از منوی افزودن ربات، پلتفرم را انتخاب کن.\n"
                "۲. توکن همان پلتفرم را ارسال کن.\n"
                "۳. پس از تأیید توکن، ربات اختصاصی اجرا می‌شود.\n"
                "۴. در ربات اختصاصی /start یا /panel را بزن.\n\n"
                "پلتفرم‌ها: بله، تلگرام، روبیکا و سروش‌پلاس.\n"
                "هر کاربر حداکثر ۲ ربات دارد.",
                reply_markup=main_keyboard(),
            )

        elif text == "🎧 پشتیبانی":
            await message.answer(
                "برای پشتیبانی با مالک ربات‌ساز در ارتباط باش.",
                reply_markup=main_keyboard(),
            )
