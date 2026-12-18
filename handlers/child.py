import asyncio
from peyk import Bot, F
from keyboards import owner_keyboard

def register_child_handlers(bot: Bot, bot_id: int, owner_id: str, manager):
    @bot.command("start")
    async def start(message):
        user = message.from_user
        if not user: return
        await manager.db.record_message(bot_id, str(user.id))
        if str(user.id) == owner_id:
            await message.answer("👋 پنل مدیریت ربات شما\nبرای مدیریت /panel را بزنید.", reply_markup=owner_keyboard())
        else:
            await message.answer("سلام! به ربات خوش آمدید. 🌟")

    @bot.command("panel")
    async def panel(message):
        if message.from_user and str(message.from_user.id) == owner_id:
            manager.clear_state(bot_id, owner_id)
            await message.answer("⚙️ پنل مدیریت ربات", reply_markup=owner_keyboard())
        else:
            await message.answer("⛔ اجازه دسترسی به پنل را ندارید.")

    @bot.message(F.text)
    async def messages(message):
        user = message.from_user
        if not user or message.text is None: return
        uid, text = str(user.id), message.text.strip()
        await manager.db.record_message(bot_id, uid)
        if text.startswith("/"): return
        if uid != owner_id:
            await message.answer("پیامت دریافت شد. ✅")
            return
        state = manager.get_state(bot_id, uid)
        if state == "broadcast":
            manager.clear_state(bot_id, uid)
            recipients = await manager.db.user_ids(bot_id)
            sent = failed = 0
            await message.answer(f"📨 شروع ارسال برای {len(recipients)} کاربر...")
            for recipient in recipients:
                try:
                    await bot.send_message(recipient, text)
                    sent += 1
                    await asyncio.sleep(0.06)
                except Exception: failed += 1
            await message.answer(f"✅ پایان ارسال\nموفق: {sent}\nناموفق: {failed}", reply_markup=owner_keyboard())
            return
        if state == "delete_confirm":
            if text == "تأیید حذف":
                manager.clear_state(bot_id, uid)
                await message.answer("ربات حذف می‌شود و اسلات شما آزاد خواهد شد.")
                asyncio.create_task(manager.delete(bot_id, owner_id))
            else:
                manager.clear_state(bot_id, uid)
                await message.answer("حذف لغو شد.", reply_markup=owner_keyboard())
            return
        if text == "⚙️ مدیریت ربات":
            stats = await manager.db.get_stats(bot_id)
            me = await bot.me()
            await message.answer(
                f"⚙️ مدیریت ربات @{me.username or 'bot'}\n\n🟢 وضعیت: روشن\n"
                f"👥 کل اعضا: {stats['users']}\n🆕 عضو امروز: {stats['today_new']}\n"
                f"🔥 فعال امروز: {stats['active_today']}\n💬 مجموع پیام‌ها: {stats['messages']}\n\n"
                "یک بخش را انتخاب کنید:", reply_markup=owner_keyboard())
        elif text == "📊 آمار اعضا":
            s = await manager.db.get_stats(bot_id)
            await message.answer(f"📊 آمار اعضا\n👥 کل: {s['users']}\n🆕 امروز: {s['today_new']}\n"
                f"🔥 فعال امروز: {s['active_today']}\n💬 پیام‌ها: {s['messages']}", reply_markup=owner_keyboard())
        elif text == "📢 ارسال همگانی":
            manager.set_state(bot_id, uid, "broadcast")
            await message.answer("متن پیام همگانی را بفرستید. برای لغو /panel را بزنید.")
        elif text == "🗑️ حذف ربات":
            manager.set_state(bot_id, uid, "delete_confirm")
            await message.answer("برای حذف دائمی این ربات عبارت «تأیید حذف» را بفرستید.")
        else:
            await message.answer("برای مشاهده پنل مدیریتی /panel را ارسال کنید.", reply_markup=owner_keyboard())
