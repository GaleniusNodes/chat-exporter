import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from test_export import _make_channel, _make_guild, _make_message

from chat_exporter.construct.message import MessageConstruct, _ReplyIndex, gather_messages
from chat_exporter.ext.discord_import import discord


class ReplyTests(unittest.TestCase):
    def setUp(self):
        self.guild = _make_guild()
        self.channel = _make_channel(self.guild)
        self.channel.fetch_message = AsyncMock()

    def message(self, msg_id, content, target=None):
        msg = _make_message(content, msg_id=msg_id, guild=self.guild)
        msg.channel = self.channel
        msg.interaction_metadata = None
        if target is not None:
            msg.reference = SimpleNamespace(message_id=target)
        return msg

    def render(self, messages):
        rendered, _ = asyncio.run(gather_messages(messages, self.guild, "UTC", True, None))
        return rendered

    def test_only_referenced_local_messages_are_indexed(self):
        messages = [self.message(i, str(i)) for i in range(10)]
        self.assertEqual(_ReplyIndex(messages).local, {})
        messages.append(self.message(10, "reply", 5))
        index = _ReplyIndex(messages)
        self.assertEqual(index.local, {5: messages[5]})
        self.assertFalse(index.repeated)

    def test_repeated_local_reference_across_message_order_is_rendered_once(self):
        target = self.message(42, "hello <tag> **world** & goodbye")
        first = self.message(1, "first", 42)
        last = self.message(2, "last", 42)
        original = first.reference
        with patch.object(
            MessageConstruct, "_render_reference", autospec=True, side_effect=MessageConstruct._render_reference
        ) as preview:
            rendered = self.render([first, target, last])

        self.channel.fetch_message.assert_not_called()
        self.assertEqual(preview.await_count, 1)
        self.assertEqual(rendered.count("hello &lt;tag&gt; <strong>world</strong> &amp; goodbye"), 3)
        self.assertNotIn("<tag>", rendered)
        self.assertLess(rendered.index('id="message-1"'), rendered.index('id="message-42"'))
        self.assertLess(rendered.index('id="message-42"'), rendered.index('id="message-2"'))
        self.assertIs(first.reference, original)
        self.assertEqual(rendered, self.render([first, target, last]))

    def test_fetched_target_and_attachment_placeholder_do_not_mutate_input(self):
        target = self.message(42, "")
        target.attachments = [object()]
        self.channel.fetch_message.return_value = target
        replies = [self.message(i, f"reply {i}", 42) for i in range(20)]

        rendered = self.render(replies)

        self.channel.fetch_message.assert_awaited_once_with(42)
        self.assertEqual(rendered.count("Click to see attachment"), 20)
        self.assertEqual(rendered.count("scrollToMessage(event, '42')"), 20)
        self.assertEqual(target.content, "")
        self.render(replies)
        self.assertEqual(self.channel.fetch_message.await_count, 2)

    def test_resolved_message_in_same_channel_does_not_need_a_fetch(self):
        resolved = MagicMock(spec=discord.Message)
        resolved.id = 42
        resolved.channel = self.channel
        resolved.author = self.message(42, "").author
        resolved.created_at = resolved.author.created_at
        resolved.edited_at = None
        resolved.content = "already here"
        resolved.interaction_metadata = None
        resolved.embeds = resolved.attachments = []
        reply = self.message(1, "reply", 42)
        reply.reference.resolved = resolved
        self.assertIn("already here", self.render([reply]))
        self.channel.fetch_message.assert_not_called()

    def test_deleted_target_preserves_forwarded_message_fallback(self):
        response = SimpleNamespace(status=404, reason="gone")
        self.channel.fetch_message.side_effect = discord.NotFound(response, "gone")
        forwarded = self.message(1, "first", 42)
        forwarded.message_snapshots = [SimpleNamespace(content="copied")]
        rendered = self.render([forwarded, self.message(2, "second", 42), self.message(3, "third", 42)])
        self.channel.fetch_message.assert_awaited_once_with(42)
        self.assertIn("copied", rendered)
        self.assertEqual(rendered.count("Original message was deleted."), 2)

    def test_transient_error_does_not_poison_later_replies(self):
        response = SimpleNamespace(status=503, reason="retry")
        self.channel.fetch_message.side_effect = [
            discord.HTTPException(response, "retry"),
            self.message(42, "available"),
        ]
        rendered = self.render([self.message(i, f"reply {i}", 42) for i in range(3)])
        self.assertEqual(self.channel.fetch_message.await_count, 2)
        self.assertEqual(rendered.count("available"), 2)

    def test_miss_in_one_channel_does_not_hide_a_target_in_another(self):
        response = SimpleNamespace(status=404, reason="gone")
        self.channel.fetch_message.side_effect = discord.NotFound(response, "gone")
        other = _make_channel(self.guild)
        other.id += 1
        other.fetch_message = AsyncMock(return_value=self.message(42, "available"))
        second = self.message(2, "second", 42)
        second.channel = other
        rendered = self.render([self.message(1, "first", 42), second])
        other.fetch_message.assert_awaited_once_with(42)
        self.assertEqual(rendered.count("Original message was deleted."), 1)
        self.assertEqual(rendered.count("available"), 1)
