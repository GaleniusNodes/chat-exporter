import asyncio
import unittest
from datetime import datetime, timezone

from test_export import _make_channel, _make_message

import chat_exporter


class HistorySelectionTests(unittest.TestCase):
    def setUp(self):
        self.channel = _make_channel()

    def message(self, msg_id):
        message = _make_message(f"entry <{msg_id}>", msg_id=msg_id, guild=self.channel.guild)
        message.interaction_metadata = None
        return message

    def test_empty_raw_export_never_reads_history(self):
        self.channel.history.side_effect = AssertionError("an empty selection must stay empty")
        rendered = asyncio.run(chat_exporter.raw_export(self.channel, [], raise_exceptions=True))
        self.channel.history.assert_not_called()
        self.assertIn("0 messages", rendered)
        self.assertNotIn('class="chatlog__message-container"', rendered)

    def test_zero_limit_skips_history(self):
        self.channel.history.side_effect = AssertionError("zero must not expand into unlimited history")
        rendered = asyncio.run(chat_exporter.export(self.channel, limit=0, raise_exceptions=True))
        self.channel.history.assert_not_called()
        self.assertIn("0 messages", rendered)

    def test_raw_export_preserves_supplied_list_and_renders_oldest_first(self):
        messages = [self.message(i) for i in (3, 2, 1)]
        rendered = asyncio.run(chat_exporter.raw_export(self.channel, messages, raise_exceptions=True))
        self.channel.history.assert_not_called()
        self.assertEqual([message.id for message in messages], [3, 2, 1])
        self.assert_chronological(rendered)

    def test_history_direction_with_and_without_after(self):
        for after in (None, datetime(2023, 12, 31, tzinfo=timezone.utc)):
            with self.subTest(after=after):

                async def history():
                    for i in (1, 2, 3) if after else (3, 2, 1):
                        yield self.message(i)

                self.channel.history.return_value = history()
                rendered = asyncio.run(chat_exporter.export(self.channel, after=after, limit=3, raise_exceptions=True))
                self.channel.history.assert_called_with(limit=3, after=after, before=None)
                self.assert_chronological(rendered)

    def assert_chronological(self, rendered):
        positions = [rendered.index(f"entry &lt;{i}&gt;") for i in (1, 2, 3)]
        self.assertEqual(positions, sorted(positions))
