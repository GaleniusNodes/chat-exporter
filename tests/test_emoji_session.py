import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from test_export import _make_channel, _make_message

import chat_exporter
from chat_exporter.ext.cache import clear_cache
from chat_exporter.ext.emoji_convert import valid_src


class EmojiSessionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        clear_cache()
        self.addCleanup(clear_cache)
        factory = patch("chat_exporter.ext.emoji_convert.aiohttp.ClientSession")
        self.factory = factory.start()
        self.addCleanup(factory.stop)
        self.session = self.factory.return_value
        self.session.__aenter__.return_value = self.session
        self.session.close = AsyncMock()
        self.session.get.return_value.__aenter__.return_value.status = 200

    async def render(self, contents):
        messages = [_make_message(text, msg_id=i) for i, text in enumerate(contents)]
        for message in messages:
            message.interaction_metadata = None
        return await chat_exporter.raw_export(_make_channel(), messages, raise_exceptions=True)

    async def test_no_session_for_text_without_unicode_emoji(self):
        await self.render(["ordinary text", "<:custom:42>"])
        self.factory.assert_not_called()

    async def test_many_distinct_emoji_share_one_lazy_session_per_export(self):
        rendered = await self.render(["🍐 🍒 🍐", "🍎 🍇 🍋"])
        self.assertEqual(rendered.count('<img class="emoji emoji--small"'), 6)
        self.factory.assert_called_once()
        self.assertEqual(self.session.get.call_count, 5)
        self.session.close.assert_awaited_once()

        await self.render(["🍎"])
        self.assertEqual(self.factory.call_count, 2)
        self.assertEqual(self.session.close.await_count, 2)

    async def test_cancellation_closes_the_active_session(self):
        self.session.get.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await self.render(["🍏"])
        self.session.close.assert_awaited_once()

    async def test_standalone_validation_still_owns_its_session(self):
        response = MagicMock()
        response.status = 404
        self.session.get.return_value.__aenter__.return_value = response
        self.assertFalse(await valid_src("https://example.org/missing.png"))
        self.session.__aexit__.assert_awaited_once()
