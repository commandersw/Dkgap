"""Soroush Plus adapter exposing the small Peyk-like interface used by Dkgap.

Only text messages and reply keyboards are currently required by Dkgap's
shared handlers. The adapter uses PySoroush's official async Bot API client.
"""
import asyncio
import inspect
import logging

from pysoroush.bot.async_bot import AsyncBot
from pysoroush.bot.types.keyboard import KeyboardButton, ReplyKeyboardMarkup

logger = logging.getLogger(__name__)


def _plain_markup(markup):
    if markup is None:
        return None
    if isinstance(markup, dict):
        return markup
    for method_name in ("to_dict", "model_dump", "dict"):
        method = getattr(markup, method_name, None)
        if callable(method):
            try:
                value = method()
                if isinstance(value, dict):
                    return value
            except Exception:
                pass
    value = getattr(markup, "keyboard", None)
    if value is not None:
        return {"keyboard": value}
    return None


def _to_splus_markup(markup):
    data = _plain_markup(markup)
    if not data:
        return None
    rows = data.get("keyboard") or data.get("rows") or []
    converted = []
    for row in rows:
        buttons = []
        for button in row:
            if isinstance(button, str):
                label = button
            elif isinstance(button, dict):
                label = button.get("text")
            else:
                label = getattr(button, "text", None)
            if label:
                buttons.append(KeyboardButton(text=str(label)))
        if buttons:
            converted.append(buttons)
    if not converted:
        return None
    return ReplyKeyboardMarkup(
        keyboard=converted,
        resize_keyboard=bool(data.get("resize_keyboard", True)),
        one_time_keyboard=data.get("one_time_keyboard"),
    )


class SplusMessage:
    """Message facade matching the attributes consumed by Dkgap handlers."""

    def __init__(self, client, message):
        self._client = client
        self._message = message
        self.message_id = getattr(message, "message_id", None)
        self.chat = getattr(message, "chat", None)
        self.chat_id = getattr(self.chat, "id", None)
        self.from_user = getattr(message, "from_user", None)
        self.text = getattr(message, "text", None)

    async def answer(self, text, **kwargs):
        chat_id = self.chat_id
        if chat_id is None:
            raise ValueError("Soroush Plus message has no chat ID")
        allowed = {
            "parse_mode", "entities", "disable_web_page_preview",
            "allow_sending_without_reply",
        }
        payload = {key: value for key, value in kwargs.items() if key in allowed}
        reply_markup = _to_splus_markup(kwargs.get("reply_markup"))
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        if self.message_id is not None:
            payload["reply_to_message_id"] = self.message_id
        return await self._client.send_message(chat_id, str(text), **payload)


class SplusBot:
    """Async Soroush Plus bot with the decorators and methods Dkgap needs."""

    platform = "splus"

    def __init__(self, token):
        # Keep debug disabled: PySoroush debug output may include tokenized URLs.
        self.client = AsyncBot(token, debug=False)
        self._commands = {}
        self._messages = []

    def me(self):
        return self.client.get_me()

    def command(self, name, filter_obj=None):
        command_name = str(name).lstrip("/").split("@", 1)[0].lower()

        def decorator(handler):
            self._commands[command_name] = handler
            return handler
        return decorator

    def message(self, filter_obj=None):
        # Dkgap currently registers only F.text handlers on Soroush Plus.
        def decorator(handler):
            self._messages.append(handler)
            return handler
        return decorator

    async def send_message(self, chat_id, text, **kwargs):
        allowed = {
            "parse_mode", "entities", "disable_web_page_preview",
            "reply_to_message_id", "allow_sending_without_reply",
        }
        payload = {key: value for key, value in kwargs.items() if key in allowed}
        reply_markup = _to_splus_markup(kwargs.get("reply_markup"))
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        return await self.client.send_message(chat_id, str(text), **payload)

    async def _dispatch(self, raw_message):
        message = SplusMessage(self.client, raw_message)
        text = message.text
        if not isinstance(text, str):
            return

        if text.startswith("/"):
            first = text.split(None, 1)[0]
            command_name = first[1:].split("@", 1)[0].lower()
            handler = self._commands.get(command_name)
            if handler is not None:
                try:
                    result = handler(message)
                    if inspect.isawaitable(result):
                        await result
                except Exception:
                    logger.exception("Soroush Plus command handler failed: command=%s", command_name)

        for handler in tuple(self._messages):
            try:
                result = handler(message)
                if inspect.isawaitable(result):
                    await result
            except Exception:
                logger.exception("Soroush Plus message handler failed")

    async def run_async(self, close_bots=False):
        offset = None
        try:
            try:
                await self.client.delete_webhook(drop_pending_updates=False)
            except Exception:
                logger.warning("Soroush Plus webhook cleanup failed; polling will continue", exc_info=True)

            while True:
                updates = await self.client.get_updates(
                    offset=offset,
                    limit=100,
                    timeout=30,
                    allowed_updates=["message"],
                )
                for update in updates or []:
                    update_id = getattr(update, "update_id", None)
                    if update_id is not None:
                        offset = int(update_id) + 1
                    raw_message = getattr(update, "message", None)
                    if raw_message is None:
                        raw_message = getattr(update, "edited_message", None)
                    if raw_message is not None:
                        await self._dispatch(raw_message)
        except asyncio.CancelledError:
            raise

    async def close(self):
        await self.client.close()
