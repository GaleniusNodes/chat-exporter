import asyncio
import unittest
from unittest.mock import patch

from chat_exporter.ext import html_generator as html


class TemplateRenderingTests(unittest.TestCase):
    def render(self, template, values):
        return asyncio.run(html.fill_out(None, template, values))

    def test_packaged_message_reuses_parts_and_preserves_input(self):
        with patch.object(html, "_PLACEHOLDER") as pattern:
            for message_id in ("123", "456"):
                rendered = self.render(
                    html.start_message,
                    [
                        ("MESSAGE_ID", message_id, html.PARSE_MODE_NONE),
                        ("MESSAGE_CONTENT", "  {{MESSAGE_ID}} &amp; text  ", html.PARSE_MODE_NONE),
                    ],
                )
                self.assertIn(f'id="message-{message_id}"', rendered)
                self.assertEqual(rendered.count(f'data-message-id="{message_id}"'), 2)
                self.assertIn("{{MESSAGE_ID}} &amp; text", rendered)
                self.assertIn("{{NAME}}", rendered)
            pattern.split.assert_not_called()

    def test_dynamic_template_is_not_retained_and_unknown_fields_survive(self):
        template = "A{{FOO}}{{MISSING}} {{FOO}} {{lower}} {x: 1}"
        rendered = self.render(template, [("FOO", "one"), ("FOO", " **two** ")])
        self.assertEqual(rendered, "A<strong>two</strong>{{MISSING}} <strong>two</strong> {{lower}} {x: 1}")
        self.assertNotIn(template, html._TEMPLATE_PARTS)

    def test_safe_and_unparsed_values_are_kept_separate(self):
        template = "{{SAFE}}|{{RAW}}|{{EMPTY}}"
        value = '<b>"hello" & \\</b>'
        rendered = self.render(
            template,
            [
                ("SAFE", value, html.PARSE_MODE_HTML_SAFE),
                ("RAW", value, html.PARSE_MODE_NONE),
                ("EMPTY", None, html.PARSE_MODE_NONE),
            ],
        )
        self.assertEqual(rendered, r"&lt;b&gt;&quot;hello&quot; &amp; \\&lt;/b&gt;|" + value + "|")

    def test_no_replacements_return_original_template(self):
        self.assertIs(self.render(html.end_message, []), html.end_message)
