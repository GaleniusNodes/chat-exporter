import html
import unittest

from chat_exporter.parse.ast import (
    AstParser,
    ChannelMentionNode,
    HtmlNode,
    RoleMentionNode,
    SlashCommandNode,
    TextNode,
    TimeMentionNode,
    UserMentionNode,
)


class MentionParsingTests(unittest.TestCase):
    def setUp(self):
        self.parser = AstParser()

    def test_adjacent_raw_and_escaped_mentions_preserve_order(self):
        text = "start<#1>&lt;@&amp;2&gt;<@!3>&lt;/ticket close:4&gt;<t:5:F>tail"
        nodes = self.parser.parse(text)
        self.assertEqual(
            [type(node) for node in nodes],
            [
                TextNode,
                ChannelMentionNode,
                RoleMentionNode,
                UserMentionNode,
                SlashCommandNode,
                TimeMentionNode,
                TextNode,
            ],
        )
        self.assertEqual([nodes[1].channel_id, nodes[2].role_id, nodes[3].user_id], [1, 2, 3])
        self.assertEqual(nodes[4].name, "ticket close")
        self.assertEqual(nodes[5].timestamp, 5)

    def test_timestamp_formats_preserve_original_spelling(self):
        for suffix, fmt in (
            ("", "%e %B %Y %H:%M"),
            (":t", "%H:%M"),
            (":T", "%T"),
            (":d", "%d/%m/%Y"),
            (":D", "%e %B %Y"),
            (":f", "%e %B %Y %H:%M"),
            (":F", "%A, %e %B %Y %H:%M"),
            (":R", "%e %B %Y %H:%M"),
        ):
            raw = f"<t:1614556800{suffix}>"
            for token in (raw, html.escape(raw)):
                with self.subTest(token=token):
                    (node,) = self.parser.parse(token)
                    self.assertIsInstance(node, TimeMentionNode)
                    self.assertEqual(node.format_str, fmt)
                    self.assertEqual(node.original, token)
                    self.assertIn(f'raw-content="{html.escape(raw)}"', node.render())

    def test_malformed_mentions_keep_their_original_fallback(self):
        for text in ("&lt;t:123:X&gt;", "&lt;@&123&gt;", "&lt;#12>", "&lt;t:12345678901234&gt;"):
            (node,) = self.parser.parse(text)
            self.assertIsInstance(node, TextNode)
            self.assertEqual(node.render(), text)
        (node,) = self.parser.parse("<t:1:x>")
        self.assertIsInstance(node, HtmlNode)
        self.assertEqual(node.render(), "<t:1:x>")
