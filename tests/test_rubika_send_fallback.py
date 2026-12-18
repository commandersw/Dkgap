"""Regression tests for Rubika reply delivery in mother and child bots."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from handlers.main import _answer as answer_mother
from handlers.child import _answer as answer_child


class RubikaApiError(Exception):
    error_code = "UNKNOWN"


class RubikaSendFallbackTests(unittest.IsolatedAsyncioTestCase):
    async def _check_api_rejection_falls_back_to_native_text(self, answer):
        bot = SimpleNamespace(
            platform="rubika",
            send_message=AsyncMock(side_effect=RubikaApiError("INVALID_INPUT")),
            client=SimpleNamespace(send_message=AsyncMock(return_value=True)),
        )
        message = SimpleNamespace(
            bot=bot,
            chat_id="u0_test_chat",
            answer=AsyncMock(),
        )

        await answer(message, "سلام", reply_markup={"keyboard": []})

        bot.send_message.assert_awaited_once_with(
            "u0_test_chat",
            "سلام",
            reply_markup={"keyboard": []},
        )
        bot.client.send_message.assert_awaited_once_with(
            "u0_test_chat",
            "سلام",
        )
        message.answer.assert_not_awaited()

    async def test_mother_bot_uses_native_text_fallback(self):
        await self._check_api_rejection_falls_back_to_native_text(answer_mother)

    async def test_child_bot_uses_native_text_fallback(self):
        await self._check_api_rejection_falls_back_to_native_text(answer_child)

    async def test_rubika_success_does_not_send_duplicate_fallback(self):
        bot = SimpleNamespace(
            platform="rubika",
            send_message=AsyncMock(return_value=True),
            client=SimpleNamespace(send_message=AsyncMock()),
        )
        message = SimpleNamespace(
            bot=bot,
            chat_id="u0_test_chat",
            answer=AsyncMock(),
        )

        await answer_mother(message, "سلام")

        bot.send_message.assert_awaited_once_with("u0_test_chat", "سلام")
        bot.client.send_message.assert_not_awaited()

    async def test_other_platforms_keep_message_answer_path(self):
        bot = SimpleNamespace(platform="bale")
        message = SimpleNamespace(bot=bot, answer=AsyncMock())

        await answer_mother(message, "سلام")

        message.answer.assert_awaited_once_with("سلام")


if __name__ == "__main__":
    unittest.main()
