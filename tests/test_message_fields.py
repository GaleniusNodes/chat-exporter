import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from test_export import _make_author, _make_guild, _make_message

from chat_exporter.construct.message import gather_messages
from chat_exporter.ext.discord_import import discord
from chat_exporter.parse.markdown import ParseMarkdown


class GeneratedFieldTests(unittest.TestCase):
    def setUp(self):
        self.guild = _make_guild()
        self.author = _make_author(name="alice", user_id=123)
        self.author.display_name = "<Alice> & Co"
        self.author.colour = "#abc123"
        self.guild.get_member.return_value = self.author

    def message(self, msg_id):
        message = _make_message(f"**body {msg_id}**", msg_id, author=self.author, guild=self.guild)
        message.type = discord.MessageType.default
        message.webhook_id = None
        message.interaction_metadata = None
        return message

    def render(self, messages):
        parsed = []
        original = ParseMarkdown.standard_message_flow

        async def record(parser):
            parsed.append(parser.content)
            return await original(parser)

        with patch.object(ParseMarkdown, "standard_message_flow", record):
            rendered, _ = asyncio.run(gather_messages(messages, self.guild, "UTC", True, None))
        return rendered, parsed

    def test_only_text_fields_are_parsed_for_a_group_and_continuation(self):
        rendered, parsed = self.render([self.message(1), self.message(2)])
        self.assertEqual(parsed, ["**body 1**", "&lt;Alice&gt; &amp; Co", "**body 2**"])
        self.assertIn('data-user-id="123"', rendered)
        self.assertIn('style="color: #abc123;"', rendered)
        self.assertIn("&lt;Alice&gt; &amp; Co", rendered)
        self.assertIn('data-timestamp="Monday,  1 January 2024 12:00"', rendered)
        self.assertIn('id="message-2"', rendered)
        self.assertLess(rendered.index("<strong>body 1</strong>"), rendered.index("<strong>body 2</strong>"))

    def test_pin_keeps_id_and_colour_out_of_markdown(self):
        pin = self.message(3)
        pin.type = discord.MessageType.pins_add
        pin.reference = SimpleNamespace(message_id=7)
        rendered, parsed = self.render([pin])
        self.assertEqual(parsed, ["&lt;Alice&gt; &amp; Co"])
        self.assertIn("scrollToMessage(event, '7')", rendered)
        self.assertIn('style="color: #abc123;"', rendered)
