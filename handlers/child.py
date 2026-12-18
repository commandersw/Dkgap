import asyncio

from peyk import Bot, F
from keyboards import owner_keyboard, cancel_keyboard, confirm_delete_keyboard


def register_child_handlers(bot: Bot, bot_id: int, owner_id: str, manager):
    @bot.command("start")
    async def start(message):
        user = message.from_user
        if not user:
            return
        await manager.db.record_message(bot_id, str(user.id))
        if str(user.id) == owner_id:
            await message.answer(
                "به پنل اختصاصی رباتت خوش آمدی.\n"
                "برای مدیریت از دکمه‌های زیر استفاده کن.",
                reply_markup=owner_keyboard(),
            )
        else:
            await message.answer("سلام! به ربات خوش آمدید.")

    @bot.command("panel")
    async def panel(message):
        user = message.from_user
        if user and str(user.id) == owner_id:
            manager.clear_state(bot_id, owner_id)
            await message.answer("پنل مدیریت ربات", reply_markup=owner_keyboard())
        else:
            await message.answer("اجازه دسترسی به پنل مدیریت را ندارید.")

    @bot.message(F.text)
    async def messages(message):
        user = message.from_user
        if not user or message.text is None:
            return

        uid = str(user.id)
        text = message.text.strip()
        await manager.db.record_message(bot_id, uid)

        if text.startswith("/"):
            return
        if uid != owner_id:
            await message.answer("پیامت دریافت شد.")
            return

        state = manager.get_state(bot_id, uid)

        if state == "broadcast":
            if text == "انصراف":
                manager.clear_state(bot_id, uid)
                await message.answer("ارسال همگانی لغو شد.", reply_markup=owner_keyboard())
                return

            manager.clear_state(bot_id, uid)
            recipients = await manager.db.user_ids(bot_id)
            sent = failed = 0
            await message.answer(f"ارسال پیام برای {len(recipients)} کاربر شروع شد...")
            for recipient in recipients:
                try:
                    await bot.send_message(recipient, text)
                    sent += 1
                    await asyncio.sleep(0.06)
                except Exception:
                    failed += 1

            await message.answer(
                "ارسال همگانی به پایان رسید.\n"
                f"موفق: {sent}\nناموفق: {failed}",
                reply_markup=owner_keyboard(),
            )
            return

        if state == "delete_confirm":
            manager.clear_state(bot_id, uid)
            if text == "تأیید حذف":
                await message.answer("درخواست حذف ثبت شد؛ ربات در حال حذف است.")
                asyncio.create_task(manager.delete(bot_id, owner_id))
            else:
                await message.answer("حذف ربات لغو شد.", reply_markup=owner_keyboard())
            return

        if text == "⚙️ مدیریت ربات":
            stats = await manager.db.get_stats(bot_id)
            me = await bot.me()
            await message.answer(
                f"مدیریت ربات @{me.username or 'bot'}\n\n"
                "وضعیت: روشن\n"
                f"تعداد اعضا: {stats['users']}\n"
                f"عضو جدید امروز: {stats['today_new']}\n"
                f"فعال امروز: {stats['active_today']}\n"
                f"مجموع پیام‌ها: {stats['messages']}",
                reply_markup=owner_keyboard(),
            )
        elif text == "📊 آمار اعضا":
            stats = await manager.db.get_stats(bot_id)
            await message.answer(
                "آمار ربات\n"
                f"کل اعضا: {stats['users']}\n"
                f"عضو امروز: {stats['today_new']}\n"
                f"فعال امروز: {stats['active_today']}\n"
                f"مجموع پیام‌ها: {stats['messages']}",
                reply_markup=owner_keyboard(),
            )
        elif text == "📢 ارسال همگانی":
            manager.set_state(bot_id, uid, "broadcast")
            await message.answer(
                "متن پیام همگانی را ارسال کن.\n"
                "برای لغو، «انصراف» را بزن یا /panel را ارسال کن.",
                reply_markup=cancel_keyboard(),
            )
        elif text == "🗑️ حذف ربات":
            manager.set_state(bot_id, uid, "delete_confirm")
            await message.answer(
                "این عملیات دائمی است. برای حذف ربات، «تأیید حذف» را بفرست.\n"
                "برای برگشت، «انصراف» را بزن.",
                reply_markup=confirm_delete_keyboard(),
            )
        elif text == "انصراف":
            manager.clear_state(bot_id, uid)
            await message.answer("به پنل مدیریت برگشتید.", reply_markup=owner_keyboard())
        else:
            await message.answer(
                "برای نمایش پنل مدیریت /panel را ارسال کن.",
                reply_markup=owner_keyboard(),
            )
