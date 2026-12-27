import asyncio
import unittest
from unittest.mock import patch

from test_export import _make_author, _make_channel, _make_message

import chat_exporter
from chat_exporter.parse.markdown import ParseMarkdown


class ParticipantMetadataTests(unittest.TestCase):
    def render(self, authors):
        channel = _make_channel()
        messages = [_make_message("test", i, author=author, guild=channel.guild) for i, author in enumerate(authors)]
        for message in messages:
            message.interaction_metadata = None
        return asyncio.run(chat_exporter.raw_export(channel, messages[::-1], raise_exceptions=True))

    def test_participant_order_count_escaping_and_legacy_discriminators(self):
        first = _make_author("user&one", 8)
        first.discriminator = "0312"
        first.display_name = "<first> & guest"
        first.joined_at = None
        second = _make_author("other#end", 2)
        parsed = []
        original = ParseMarkdown.standard_message_flow

        async def record(parser):
            parsed.append(parser.content)
            return await original(parser)

        with patch.object(ParseMarkdown, "standard_message_flow", record):
            rendered = self.render([first, second, first])
        self.assertNotIn("#0312", parsed)
        self.assertEqual(rendered.count('id="meta-popout-8"'), 1)
        first_pos = rendered.index('id="meta-popout-8"')
        second_pos = rendered.index('id="meta-popout-2"')
        self.assertLess(first_pos, second_pos)
        first_card = rendered[first_pos:second_pos]
        self.assertIn('<div class="meta__user">user&amp;one</div>', first_card)
        self.assertIn('<div class="meta__display-name">&lt;first&gt; &amp; guest</div>', first_card)
        self.assertIn('<div class="meta__discriminator">#0312</div>', first_card)
        self.assertIn('<div class="meta__value">2</div>', first_card)
        self.assertIn("Unknown", first_card)
        self.assertIn('<div class="meta__user">other#end</div>', rendered[second_pos:])
        self.assertIn('<div class="meta__discriminator"></div>', rendered[second_pos:])

    def test_avatar_attribute_is_escaped(self):
        author = _make_author("alice", 9)
        author.display_avatar = 'https://example.org/a?x=1&title="name"'
        rendered = self.render([author])
        card = rendered[rendered.index('id="meta-popout-9"'):]
        self.assertIn('src="https://example.org/a?x=1&amp;title=&quot;name&quot;"', card)
