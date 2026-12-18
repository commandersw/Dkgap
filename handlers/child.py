import asyncio
import logging

from peyk import Bot, F
from keyboards import owner_keyboard, owner_entry_keyboard, cancel_keyboard, confirm_delete_keyboard

logger = logging.getLogger(__name__)


async def _answer(message, text, **kwargs):
    # Rubika's normalized Message.answer() always adds reply_to_message_id.
    # Use the bound Bot facade so the platform renderer creates a native
    # chat_keypad without relying on reply metadata for each update type.
    bot = getattr(message, "bot", None)
    if getattr(bot, "platform", None) == "rubika":
        chat_id = getattr(message, "chat_id", None)
        if chat_id is not None:
            try:
                await bot.send_message(chat_id, text, **kwargs)
                return
            except Exception as exc:
                logger.exception("Rubika child-bot facade send failed")
                # Do not retry transport timeouts: the first send may have landed.
                if getattr(exc, "error_code", None) is not None:
                    try:
                        await bot.client.send_message(str(chat_id), str(text))
                        return
                    except Exception:
                        logger.exception("Rubika child-bot native text fallback failed")
                return

    try:
        await message.answer(text, **kwargs)
    except Exception as exc:
        logger.exception("Could not send child-bot response")
        # A platform may reject a keyboard payload while still accepting text.
        # Retry only explicit API errors; network timeouts could have sent already.
        if kwargs.get("reply_markup") is not None and getattr(exc, "error_code", None) is not None:
            fallback = dict(kwargs)
            fallback.pop("reply_markup", None)
            try:
                await message.answer(text, **fallback)
            except Exception:
                logger.exception("Text-only fallback failed for child-bot response")


def register_child_handlers(bot: Bot, bot_id: int, owner_id: str, manager):
    @bot.command("start")
    async def start(message):
        if not manager.claim_message(bot_id, message):
            return
        user = message.from_user
        if not user:
            return

        await manager.db.record_message(bot_id, str(user.id))
        await _answer(message, "سلام! به ربات خوش آمدید. 🤖")
        if str(user.id) == owner_id:
            await _answer(
                message,
                "شما مالک این ربات هستید.\n"
                "برای مدیریت ربات می‌توانید دستور /panel را ارسال کنید یا از دکمه زیر استفاده کنید.",
                reply_markup=owner_entry_keyboard(),
            )

    @bot.command("panel")
    async def panel(message):
        if not manager.claim_message(bot_id, message):
            return
        user = message.from_user
        if user and str(user.id) == owner_id:
            manager.clear_state(bot_id, owner_id)
            await _answer(message, "پنل مدیریت ربات", reply_markup=owner_keyboard())
        else:
            await _answer(message, "اجازه دسترسی به پنل مدیریت را ندارید.")

    @bot.command("stats")
    async def stats_command(message):
        if not manager.claim_message(bot_id, message):
            return
        user = message.from_user
        if not user or str(user.id) != owner_id:
            await _answer(message, "اجازه دسترسی ندارید.")
            return
        stats = await manager.db.get_stats(bot_id)
        await _answer(
            message,
            "📊 آمار ربات\n"
            f"کل اعضا: {stats['users']}\n"
            f"عضو جدید امروز: {stats['today_new']}\n"
            f"فعال امروز: {stats['active_today']}\n"
            f"مجموع پیام‌ها: {stats['messages']}",
            reply_markup=owner_keyboard(),
        )

    @bot.message(F.text)
    async def messages(message):
        if not manager.claim_message(bot_id, message):
            return
        user = message.from_user
        if not user or message.text is None:
            return

        uid = str(user.id)
        text = message.text.strip()
        await manager.db.record_message(bot_id, uid)

        if text.startswith("/"):
            return
        if uid != owner_id:
            await _answer(message, "پیامت دریافت شد.")
            return

        state = manager.get_state(bot_id, uid)

        if state == "broadcast":
            if text == "انصراف":
                manager.clear_state(bot_id, uid)
                await _answer(message, "ارسال همگانی لغو شد.", reply_markup=owner_keyboard())
                return

            manager.clear_state(bot_id, uid)
            recipients = await manager.db.user_ids(bot_id)
            sent = failed = 0
            await _answer(message, f"ارسال پیام برای {len(recipients)} کاربر شروع شد...")
            for recipient in recipients:
                try:
                    await bot.send_message(recipient, text)
                    sent += 1
                    await asyncio.sleep(0.08)
                except Exception as exc:
                    failed += 1
                    # Do not log exception text: some HTTP errors may contain
                    # credential-bearing request URLs. The type and API code
                    # are enough to identify the failure family safely.
                    logger.warning(
                        "Broadcast delivery failed: bot=%s recipient_id=%s error_type=%s error_code=%s",
                        bot_id,
                        recipient,
                        type(exc).__name__,
                        getattr(exc, "error_code", None),
                    )

            await _answer(
                message,
                "ارسال همگانی به پایان رسید.\n"
                f"موفق: {sent}\nناموفق: {failed}",
                reply_markup=owner_keyboard(),
            )
            return

        if state == "delete_confirm":
            manager.clear_state(bot_id, uid)
            if text == "تأیید حذف":
                await _answer(message, "درخواست حذف ثبت شد؛ ربات در حال حذف است.")
                asyncio.create_task(manager.delete(bot_id, owner_id))
            else:
                await _answer(message, "حذف ربات لغو شد.", reply_markup=owner_keyboard())
            return

        if text == "🛠 پنل مدیریت":
            await _answer(message, "پنل مدیریت ربات", reply_markup=owner_keyboard())
        elif text == "⚙️ مدیریت ربات":
            stats = await manager.db.get_stats(bot_id)
            me = await bot.me()
            await _answer(
                message,
                f"مدیریت ربات @{me.username or 'bot'}\n\n"
                "وضعیت: روشن\n"
                f"تعداد اعضا: {stats['users']}\n"
                f"عضو جدید امروز: {stats['today_new']}\n"
                f"فعال امروز: {stats['active_today']}\n"
                f"مجموع پیام‌ها: {stats['messages']}\n\n"
                "برای توقف یا راه‌اندازی مجدد، از پنل ربات‌ساز مادر استفاده کن.",
                reply_markup=owner_keyboard(),
            )
        elif text == "📊 آمار اعضا":
            stats = await manager.db.get_stats(bot_id)
            await _answer(
                message,
                "📊 آمار ربات\n"
                f"کل اعضا: {stats['users']}\n"
                f"عضو جدید امروز: {stats['today_new']}\n"
                f"فعال امروز: {stats['active_today']}\n"
                f"مجموع پیام‌ها: {stats['messages']}",
                reply_markup=owner_keyboard(),
            )
        elif text == "📢 ارسال همگانی":
            manager.set_state(bot_id, uid, "broadcast")
            await _answer(
                message,
                "متن پیام همگانی را ارسال کن.\n"
                "برای لغو، «انصراف» را بزن یا /panel را ارسال کن.",
                reply_markup=cancel_keyboard(),
            )
        elif text == "🗑️ حذف ربات":
            manager.set_state(bot_id, uid, "delete_confirm")
            await _answer(
                message,
                "این عملیات دائمی است و اطلاعات آماری ربات را هم پاک می‌کند.\n"
                "برای حذف ربات، «تأیید حذف» را بفرست.\n"
                "برای برگشت، «انصراف» را بزن.",
                reply_markup=confirm_delete_keyboard(),
            )
        elif text == "انصراف":
            manager.clear_state(bot_id, uid)
            await _answer(message, "به پنل مدیریت برگشتید.", reply_markup=owner_keyboard())
        else:
            await _answer(
                message,
                "برای نمایش پنل مدیریت /panel و برای مشاهده آمار /stats را ارسال کن.",
                reply_markup=owner_keyboard(),
            )
