import asyncio
import logging
from peyk import Bot
from config import MAIN_BOT_TOKEN, OWNER_ID, ENCRYPTION_KEY, DATABASE_URL, LOG_LEVEL, validate_config
from database import Database
from utils.security import TokenCipher
from core.manager import BotManager
from handlers.main import register_main_handlers

async def main():
    validate_config()
    logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    logger = logging.getLogger("dkgap")
    db = Database(DATABASE_URL)
    await db.initialize()
    manager = BotManager(db, TokenCipher(ENCRYPTION_KEY), OWNER_ID)
    main_bot = Bot(MAIN_BOT_TOKEN, platform="bale")
    try:
        me = await main_bot.me()
        logger.info("Main bot connected: @%s", me.username or me.first_name)
        register_main_handlers(main_bot, manager)
        await manager.restore_active()
        logger.info("Dkgap started; 100 bots is a target requiring load testing.")
        await main_bot.run_async()
    finally:
        await manager.stop_all()
        await main_bot.close()
        await db.close()

if __name__ == "__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: print("\nDkgap stopped.")
