import asyncio
import logging

from peyk import Bot
from config import MAX_BOTS_PER_USER, PLATFORM_LABELS
from database import BotRecord
from sqlalchemy import select

logger = logging.getLogger(__name__)


class BotManager:
    def __init__(self, db, cipher):
        self.db, self.cipher = db, cipher
        self.running = {}
        self.user_states = {}

    def set_state(self, bot_key, user_id, state):
        self.user_states[(bot_key, str(user_id))] = state

    def get_state(self, bot_key, user_id):
        return self.user_states.get((bot_key, str(user_id)))

    def clear_state(self, bot_key, user_id):
        self.user_states.pop((bot_key, str(user_id)), None)

    async def validate_token(self, token, platform):
        token = token.strip()
        if platform not in PLATFORM_LABELS:
            return None, None, "پلتفرم انتخاب‌شده پشتیبانی نمی‌شود."
        if len(token) < 15:
            return None, None, "توکن معتبر به نظر نمی‌رسد."

        candidate = None
        try:
            candidate = Bot(token, platform=platform)
            me = await asyncio.wait_for(candidate.me(), timeout=25)
            return candidate, me, "OK"
        except Exception:
            if candidate is not None:
                try:
                    await candidate.close()
                except Exception:
                    pass
            label = PLATFORM_LABELS.get(platform, platform)
            return None, None, (
                f"توکن ربات {label} تأیید نشد یا API آن در دسترس نیست؛ "
                "توکن و پلتفرم را بررسی کنید."
            )

    async def register(self, owner_id, token, platform):
        current = await self.db.list_bots(owner_id, platform=platform)
        if len(current) >= MAX_BOTS_PER_USER:
            return False, "⛔ هر کاربر حداکثر ۲ ربات دارد و اسلات‌های شما پر است.", None

        candidate, me, error = await self.validate_token(token, platform)
        if candidate is None:
            return False, error, None

        try:
            ok, msg, bot_id = await self.db.add_bot(
                owner_id,
                me,
                self.cipher.encrypt(token.strip()),
                self.cipher.fingerprint(token.strip()),
                MAX_BOTS_PER_USER,
                platform=platform,
            )
        finally:
            try:
                await candidate.close()
            except Exception:
                logger.exception("Could not close token validation client")

        if not ok:
            return False, msg, None

        record = await self.db.get_bot(bot_id)
        await self.start_record(record)
        label = PLATFORM_LABELS.get(platform, platform)
        return True, f"✅ ربات {label} @{me.username or me.first_name} ثبت و اجرا شد.", bot_id

    async def start_record(self, record):
        current = self.running.get(record.id)
        if current and not current[1].done():
            return

        token = self.cipher.decrypt(record.encrypted_token)
        platform = getattr(record, "platform", "bale") or "bale"
        bot = Bot(token, platform=platform)

        from handlers.child import register_child_handlers
        register_child_handlers(bot, record.id, str(record.owner_id), self)

        task = asyncio.create_task(
            bot.run_async(),
            name=f"managed-bot-{platform}-{record.id}",
        )
        self.running[record.id] = (bot, task)
        task.add_done_callback(
            lambda done, bid=record.id: self._task_done(bid, done)
        )
        logger.info(
            "Started managed bot id=%s platform=%s",
            record.id,
            platform,
        )

    def _task_done(self, bot_id, task):
        try:
            error = task.exception()
        except asyncio.CancelledError:
            error = None
        if error:
            logger.error("Managed bot %s stopped: %s", bot_id, error)
        current = self.running.get(bot_id)
        if current and current[1] is task:
            self.running.pop(bot_id, None)

    async def stop(self, bot_id):
        item = self.running.pop(bot_id, None)
        if not item:
            return
        bot, task = item
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            pass
        try:
            await bot.close()
        except Exception:
            logger.exception("Could not close managed bot id=%s", bot_id)

    async def stop_all(self):
        for bot_id in list(self.running):
            await self.stop(bot_id)

    async def restore_active(self):
        async with self.db.sessions() as session:
            rows = await session.scalars(
                select(BotRecord).where(BotRecord.is_active.is_(True))
            )
            records = list(rows)

        logger.info("Restoring %s active managed bots", len(records))
        for record in records:
            try:
                await self.start_record(record)
            except Exception:
                logger.exception(
                    "Could not restore bot id=%s platform=%s",
                    record.id,
                    getattr(record, "platform", "bale"),
                )

    async def delete(self, bot_id, owner_id):
        record = await self.db.get_bot(bot_id)
        if not record or str(record.owner_id) != str(owner_id):
            return False
        await self.stop(bot_id)
        return await self.db.delete_bot(bot_id, owner_id)
