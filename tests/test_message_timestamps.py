import asyncio
import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch

import pytz
from test_export import _make_channel, _make_guild, _make_message

from chat_exporter.construct.message import gather_messages


class TimestampTests(unittest.TestCase):
    def setUp(self):
        self.guild = _make_guild()
        self.channel = _make_channel(self.guild)

    def message(self, msg_id, created, edited=None):
        msg = _make_message("body", msg_id, created_at=created, guild=self.guild)
        msg.channel = self.channel
        msg.interaction_metadata = None
        msg.edited_at = edited
        return msg

    def render(self, messages, military_time=True):
        return asyncio.run(gather_messages(messages, self.guild, "Europe/Athens", military_time, None))[0]

    def test_timezone_is_resolved_once_across_message_groups_and_edits(self):
        messages = [
            self.message(i, datetime(2024, 1, 1, i, tzinfo=pytz.utc), datetime(2024, 1, 1, i, 5, tzinfo=pytz.utc))
            for i in range(10)
        ]
        with patch("chat_exporter.construct.message.timezone", wraps=pytz.timezone) as lookup:
            rendered = self.render(messages)
        lookup.assert_called_once_with("Europe/Athens")
        self.assertIn("01-01-2024 02:00", rendered)
        self.assertIn("01-01-2024 11:00", rendered)
        self.assertEqual(rendered.count("(edited)"), 10)

    def test_naive_utc_and_aware_edits_across_dst_change(self):
        created = datetime(2024, 3, 31, 0, 55)
        edited = datetime(2024, 3, 31, 1, 5, tzinfo=pytz.utc)
        rendered = self.render([self.message(1, created, edited)], military_time=False)
        self.assertIn("31-03-2024 02:55 AM", rendered)
        self.assertIn('02:55 AM"', rendered)
        self.assertIn('04:05 AM">(edited)', rendered)

    def test_reply_only_needs_the_target_edit_timestamp(self):
        target = self.message(1, datetime(2024, 7, 1, 10), datetime(2024, 7, 1, 12, 45, tzinfo=pytz.utc))
        reply = self.message(2, datetime(2024, 7, 1, 13, tzinfo=pytz.utc))
        reply.reference = SimpleNamespace(message_id=target.id)
        rendered = self.render([target, reply])
        self.assertEqual(rendered.count('15:45">(edited)'), 2)
        self.assertIn("01-07-2024 16:00", rendered)
