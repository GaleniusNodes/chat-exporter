import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from chat_exporter.parse.markdown import ParseMarkdown


class EmojiRenderingTests(unittest.TestCase):
    def test_ascii_and_custom_emoji_skip_grapheme_iteration(self):
        text = "hello &amp; **world** &lt;:one:12&gt; <:two:34> &lt;a:three:56&gt; <a:four:78>"
        with patch("chat_exporter.ext.emoji_convert.graphemes") as graphemes:
            plain = asyncio.run(ParseMarkdown("hello &amp; **world**").standard_message_flow())
            rendered = asyncio.run(ParseMarkdown(text).standard_message_flow())

        graphemes.assert_not_called()
        self.assertEqual(plain, "hello &amp; <strong>world</strong>")
        self.assertEqual(rendered.count('<img class="emoji emoji--small"'), 4)
        offsets = [rendered.index(f"/emojis/{image}") for image in ("12.png", "34.png", "56.gif", "78.gif")]
        self.assertEqual(offsets, sorted(offsets))

    def test_code_and_literal_placeholder_text_are_unchanged(self):
        text = "{{SHIELD_0}} `&lt;:no:7&gt; 😀` ```py\n<a:no:9>\n``` &lt;:yes:42&gt;"
        with patch("chat_exporter.ext.emoji_convert.valid_src") as lookup:
            rendered = asyncio.run(ParseMarkdown(text).standard_message_flow())

        lookup.assert_not_called()
        self.assertIn('{{SHIELD_0}} <span class="pre pre-inline">&lt;:no:7&gt; 😀</span>', rendered)
        self.assertIn('<div class="pre pre--multiline language-py"><a:no:9></div>', rendered)
        self.assertEqual(rendered.count("<img "), 1)
        self.assertIn("/emojis/42.png", rendered)

    def test_mixed_text_preserves_unicode_clusters_and_escaped_entities(self):
        text = "A &amp; B 👩‍💻 then 1️⃣!"
        with patch("chat_exporter.ext.emoji_convert.valid_src", new_callable=AsyncMock, return_value=True) as lookup:
            rendered = asyncio.run(ParseMarkdown(text).standard_message_flow())

        self.assertEqual(lookup.await_count, 2)
        self.assertTrue(rendered.startswith("A &amp; B "))
        self.assertLess(rendered.index('alt="👩‍💻"'), rendered.index('alt="1️⃣"'))
        self.assertTrue(rendered.endswith("!"))
