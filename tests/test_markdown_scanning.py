import unittest
from unittest.mock import patch

from chat_exporter.parse.ast import AstParser, TextNode


class MarkdownScanningTests(unittest.TestCase):
    def setUp(self):
        self.parser = AstParser()

    def render(self, text):
        return "".join(node.render() for node in self.parser.parse(text))

    def test_literal_text_skips_inline_parser(self):
        text = "the highest hill &amp; the highway 🏔 " * 100
        with patch.object(self.parser, "_parse_inline") as parse_inline:
            self.assertEqual(self.render(text), text)
        parse_inline.assert_not_called()

    def test_literal_runs_keep_adjacent_markup_in_order(self):
        text = "hhh&amp;http://example.org**hello** &lt;#12&gt; @here\n-# end"
        self.assertEqual(
            self.render(text),
            'hhh&amp;<a href="http://example.org">http://example.org</a><strong>hello</strong> '
            '#deleted-channel <span class="mention" title="here">@here</span><br><small>end</small>',
        )

    def test_indented_list_and_escaped_quote_are_still_blocks(self):
        self.assertIn('<li class="markup">first</li>', self.render("  - first"))
        self.assertIn('class="quote"', self.render("&gt; hello"))

    def test_unmatched_and_partial_tokens_stay_literal(self):
        text = "http h&g &gt &amp; < [ * _ ~ | @later #hi -"
        nodes = self.parser.parse(text)
        self.assertEqual(len(nodes), 1)
        self.assertIsInstance(nodes[0], TextNode)
        self.assertEqual(nodes[0].text, text)
