import asyncio
import logging

from peyk import Bot

from config import (
    ENCRYPTION_KEY,
    DATABASE_URL,
    LOG_LEVEL,
    get_enabled_main_bots,
    validate_config,
)
from database import Database
from utils.security import TokenCipher
from core.manager import BotManager
from handlers.main import register_main_handlers


async def _run_main_bot(bot, platform, logger):
    try:
        await bot.run_async()
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("Main bot polling stopped on platform=%s", platform)
    finally:
        try:
            await bot.close()
        except Exception:
            logger.exception("Could not close main bot on platform=%s", platform)


async def main():
    validate_config()

    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logger = logging.getLogger("dkgap")

    db = Database(DATABASE_URL)
    await db.initialize()

    manager = BotManager(db, TokenCipher(ENCRYPTION_KEY))
    main_bots = []

    try:
        enabled_configs = get_enabled_main_bots()

        # هر پلتفرم جداگانه بررسی می‌شود؛ خطای یک توکن، بقیه را متوقف نمی‌کند.
        for platform, token, label in enabled_configs:
            candidate = None
            try:
                candidate = Bot(token, platform=platform)
                me = await asyncio.wait_for(candidate.me(), timeout=25)
                register_main_handlers(candidate, manager, platform)
                main_bots.append((candidate, platform, label, me))
                logger.info(
                    "Main bot connected: platform=%s username=@%s",
                    platform,
                    me.username or me.first_name,
                )
            except Exception:
                logger.exception(
                    "Could not connect main bot for %s; other platforms will continue.",
                    label,
                )
                if candidate is not None:
                    try:
                        await candidate.close()
                    except Exception:
                        pass

        if not main_bots:
            raise RuntimeError(
                "هیچ ربات مادری متصل نشد. توکن‌ها و سوییچ‌های config.py را بررسی کنید."
            )

        await manager.restore_active()

        logger.info(
            "Dkgap started with %s main platform(s). "
            "Each platform runs in its own asyncio task.",
            len(main_bots),
        )

        tasks = [
            asyncio.create_task(
                _run_main_bot(bot, platform, logger),
                name=f"dkgap-main-{platform}",
            )
            for bot, platform, _, _ in main_bots
        ]

        # استثنای یک polling باعث لغو task پلتفرم‌های دیگر نمی‌شود.
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for (bot, platform, label, _), result in zip(main_bots, results):
            if isinstance(result, BaseException) and not isinstance(
                result, asyncio.CancelledError
            ):
                logger.error(
                    "Main bot task failed: platform=%s label=%s error=%r",
                    platform,
                    label,
                    result,
                )

    finally:
        await manager.stop_all()
        for bot, _, _, _ in main_bots:
            try:
                await bot.close()
            except Exception:
                pass
        await db.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nDkgap stopped.")
