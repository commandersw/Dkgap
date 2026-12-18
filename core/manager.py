import asyncio
import logging
from peyk import Bot
from config import MAX_BOTS_PER_USER
from database import BotRecord
from sqlalchemy import select

logger = logging.getLogger(__name__)

class BotManager:
    def __init__(self, db, cipher, owner_id):
        self.db, self.cipher, self.owner_id = db, cipher, str(owner_id)
        self.running = {}
        self.user_states = {}

    def set_state(self, bot_key, user_id, state):
        self.user_states[(bot_key, str(user_id))] = state

    def get_state(self, bot_key, user_id):
        return self.user_states.get((bot_key, str(user_id)))

    def clear_state(self, bot_key, user_id):
        self.user_states.pop((bot_key, str(user_id)), None)

    async def validate_token(self, token):
        token = token.strip()
        if len(token) < 15: return None, None, "توکن معتبر به نظر نمی‌رسد."
        candidate = Bot(token, platform="bale")
        try:
            me = await asyncio.wait_for(candidate.me(), timeout=20)
            return candidate, me, "OK"
        except Exception:
            await candidate.close()
            return None, None, "توکن تأیید نشد یا API بله در دسترس نیست؛ توکن را بررسی کنید."

    async def register(self, owner_id, token):
        current = await self.db.list_bots(owner_id)
        if len(current) >= MAX_BOTS_PER_USER:
            return False, "⛔ هر کاربر حداکثر ۲ ربات دارد و اسلات‌های شما پر است.", None
        candidate, me, error = await self.validate_token(token)
        if candidate is None: return False, error, None
        try:
            ok, msg, bot_id = await self.db.add_bot(owner_id, me, self.cipher.encrypt(token.strip()),
                self.cipher.fingerprint(token.strip()), MAX_BOTS_PER_USER)
        finally:
            await candidate.close()
        if not ok: return False, msg, None
        record = await self.db.get_bot(bot_id)
        await self.start_record(record)
        return True, f"✅ ربات @{me.username or me.first_name} ثبت و اجرا شد.", bot_id

    async def start_record(self, record):
        if record.id in self.running and not self.running[record.id][1].done(): return
        token = self.cipher.decrypt(record.encrypted_token)
        bot = Bot(token, platform="bale")
        from handlers.child import register_child_handlers
        register_child_handlers(bot, record.id, str(record.owner_id), self)
        task = asyncio.create_task(bot.run_async(), name=f"managed-bot-{record.id}")
        self.running[record.id] = (bot, task)
        task.add_done_callback(lambda done, bid=record.id: self._task_done(bid, done))
        logger.info("Started managed bot id=%s", record.id)

    def _task_done(self, bot_id, task):
        try: error = task.exception()
        except asyncio.CancelledError: error = None
        if error: logger.error("Managed bot %s stopped: %s", bot_id, error)
        current = self.running.get(bot_id)
        if current and current[1] is task: self.running.pop(bot_id, None)

    async def stop(self, bot_id):
        item = self.running.pop(bot_id, None)
        if not item: return
        bot, task = item
        task.cancel()
        try: await task
        except (asyncio.CancelledError, Exception): pass
        await bot.close()

    async def stop_all(self):
        for bot_id in list(self.running): await self.stop(bot_id)

    async def restore_active(self):
        async with self.db.sessions() as s:
            rows = await s.scalars(select(BotRecord).where(BotRecord.is_active.is_(True)))
            records = list(rows)
        logger.info("Restoring %s active managed bots", len(records))
        for record in records:
            try: await self.start_record(record)
            except Exception: logger.exception("Could not restore bot id=%s", record.id)

    async def delete(self, bot_id, owner_id):
        record = await self.db.get_bot(bot_id)
        if not record or str(record.owner_id) != str(owner_id): return False
        await self.stop(bot_id)
        return await self.db.delete_bot(bot_id, owner_id)
