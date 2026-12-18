"""Small compatibility patches for confirmed Peyk polling edge cases."""

import logging

logger = logging.getLogger(__name__)


def install_polling_compat():
    """Avoid calling Splus getWebhookInfo, which is not in its confirmed API surface.

    Splus confirms deleteWebhook and getUpdates, but the installed Peyk polling
    preparation currently probes getWebhookInfo before starting. Remove any
    webhook directly through the confirmed deleteWebhook method instead.
    """
    from peyk.dispatcher import polling

    current = polling.prepare_polling
    if getattr(current, "_dkgap_compat", False):
        return

    async def prepare_polling(bot, *, skip_updates):
        if bot.platform == "splus":
            await bot.client.delete_webhook(drop_pending_updates=skip_updates)
            logger.info("splus: removed webhook before polling")
            return
        await current(bot, skip_updates=skip_updates)

    prepare_polling._dkgap_compat = True
    polling.prepare_polling = prepare_polling
