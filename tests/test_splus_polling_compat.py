"""Regression tests for the Splus polling compatibility layer."""

import unittest
from types import SimpleNamespace

from peyk.dispatcher import polling

from utils.peyk_compat import install_polling_compat


class SplusPollingCompatTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.original_prepare_polling = polling.prepare_polling

    async def asyncTearDown(self):
        polling.prepare_polling = self.original_prepare_polling

    async def test_splus_cleanup_failure_does_not_abort_polling_setup(self):
        class Client:
            called = False

            async def delete_webhook(self, **kwargs):
                self.called = True
                raise RuntimeError("simulated webhook cleanup failure")

        client = Client()
        bot = SimpleNamespace(platform="splus", client=client)

        install_polling_compat()
        await polling.prepare_polling(bot, skip_updates=False)

        self.assertTrue(client.called)

    async def test_splus_cleanup_receives_skip_updates_flag(self):
        class Client:
            kwargs = None

            async def delete_webhook(self, **kwargs):
                self.kwargs = kwargs
                return True

        client = Client()
        bot = SimpleNamespace(platform="splus", client=client)

        install_polling_compat()
        await polling.prepare_polling(bot, skip_updates=True)

        self.assertEqual(client.kwargs, {"drop_pending_updates": True})

    async def test_other_platforms_keep_peyk_default_preparation(self):
        calls = []

        class Client:
            async def get_webhook_info(self):
                calls.append("get_webhook_info")
                return SimpleNamespace(url="")

        bot = SimpleNamespace(platform="bale", client=Client())

        install_polling_compat()
        await polling.prepare_polling(bot, skip_updates=False)

        self.assertEqual(calls, ["get_webhook_info"])


if __name__ == "__main__":
    unittest.main()
