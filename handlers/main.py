from peyk import Bot, F

from config import PLATFORM_LABELS
from keyboards import main_keyboard


def register_main_handlers(bot: Bot, manager, state_key: str):
    # The user ID belongs to one messenger. Create child bots on this same platform.
    platform = state_key
    platform_label = PLATFORM_LABELS[platform]

    @bot.command("start")
    async def start(message):
        user = message.from_user
        if not user:
            return
        await message.answer(
            "سلام! 👋\n"
            "به ربات‌ساز دارکنایت خوش آمدید. 🤖\n\n"
            f"این نسخه روی پلتفرم {platform_label} فعال است.\n"
            "هر کاربر در این پلتفرم حداکثر ۲ ربات اختصاصی می‌تواند داشته باشد.",
            reply_markup=main_keyboard(),
        )

    @bot.command("panel")
    async def panel(message):
        if message.from_user:
            manager.clear_state(platform, str(message.from_user.id))
            await message.answer("منوی اصلی ربات‌ساز", reply_markup=main_keyboard())

    @bot.message(F.text)
    async def text_router(message):
        user = message.from_user
        if not user or message.text is None:
            return

        uid = str(user.id)
        text = message.text.strip()
        state = manager.get_state(platform, uid)

        # Commands such as /panel must never be mistaken for bot tokens.
        if text.startswith("/"):
            return

        if state == "awaiting_token":
            manager.clear_state(platform, uid)
            _, result, _ = await manager.register(uid, text, platform)
            await message.answer(result, reply_markup=main_keyboard())
            return

        if text == "➕ افزودن ربات":
            bots = await manager.db.list_bots(uid, platform=platform)
            if len(bots) >= 2:
                await message.answer(
                    "⛔ هر دو اسلات شما در این پلتفرم پر است. "
                    "ابتدا یکی از ربات‌هایت را از پنل همان ربات حذف کن.",
                    reply_markup=main_keyboard(),
                )
                return

            manager.set_state(platform, uid, "awaiting_token")
            await message.answer(
                f"توکن ربات {platform_label} را ارسال کن.\n"
                f"اسلات‌های استفاده‌شده در {platform_label}: {len(bots)}/2\n"
                "برای لغو، /panel را بزن.\n\n"
                "توکن را فقط در همین گفت‌وگوی خصوصی با ربات مادر ارسال کن."
            )

        elif text == "🤖 ربات‌های من":
            bots = await manager.db.list_bots(uid, platform=platform)
            if not bots:
                await message.answer(
                    f"هنوز رباتی در پلتفرم {platform_label} ثبت نکرده‌ای.",
                    reply_markup=main_keyboard(),
                )
                return

            lines = [f"🤖 ربات‌های شما در {platform_label}:"]
            for item in bots:
                status = "🟢 روشن" if item.is_active else "⚫ خاموش"
                lines.append(
                    f"\n#{item.id} | @{item.username or item.display_name} | {status}"
                )
                if item.username and platform == "bale":
                    lines.append(f"https://ble.ir/{item.username}")
                elif item.username and platform == "telegram":
                    lines.append(f"https://t.me/{item.username}")

            lines.append(f"\nاسلات‌ها: {len(bots)}/2")
            await message.answer("\n".join(lines), reply_markup=main_keyboard())

        elif text == "📖 راهنمای استفاده":
            await message.answer(
                "📖 راهنمای استفاده\n"
                f"۱. این ربات‌ساز روی {platform_label} کار می‌کند.\n"
                "۲. «افزودن ربات» را بزن و توکن ربات همین پلتفرم را ارسال کن.\n"
                "۳. پس از تأیید توکن، ربات اختصاصی اجرا می‌شود.\n"
                "۴. در ربات اختصاصی /start یا /panel را بزن.\n"
                "هر کاربر در هر پلتفرم حداکثر ۲ ربات دارد.",
                reply_markup=main_keyboard(),
            )

        elif text == "🎧 پشتیبانی":
            await message.answer(
                "برای پشتیبانی با مالک ربات‌ساز در ارتباط باش.",
                reply_markup=main_keyboard(),
            )
