import asyncio
import unittest
from unittest.mock import AsyncMock

from test_export import _make_author, _make_guild, _make_message

from chat_exporter.construct.message import gather_messages


class MemberCacheTests(unittest.TestCase):
    def render(self, guild, authors):
        messages = [_make_message(str(i), i, author=author, guild=guild) for i, author in enumerate(authors)]
        for message in messages:
            message.interaction_metadata = None
        return asyncio.run(gather_messages(messages, guild, "UTC", True, None))

    def test_one_fetch_per_member_id_across_distinct_author_objects(self):
        guild = _make_guild()
        member = _make_author(user_id=42)
        member.colour = "#abc123"
        member.display_icon = "https://example.org/icon"
        guild.fetch_member = AsyncMock(return_value=member)
        authors = [_make_author(name=f"name{i}", user_id=42) for i in range(20)]

        rendered, meta = self.render(guild, authors)

        guild.get_member.assert_called_once_with(42)
        guild.fetch_member.assert_awaited_once_with(42)
        self.assertEqual(rendered.count("color: #abc123;"), 20)
        self.assertEqual(rendered.count("https://example.org/icon"), 20)
        self.assertEqual(meta[42][4], 20)

    def test_cached_member_does_not_cross_guild_or_export_boundaries(self):
        author = _make_author(user_id=42)
        for guild_id, colour in ((1, "#123456"), (2, "#987654"), (1, "#abcdef")):
            guild = _make_guild(guild_id=guild_id)
            member = _make_author(user_id=42)
            member.colour = colour
            guild.get_member.return_value = member

            rendered, _ = self.render(guild, [author, author])

            self.assertEqual(rendered.count(f"color: {colour};"), 2)
            guild.get_member.assert_called_once_with(42)
            guild.fetch_member.assert_not_called()

    def test_missing_members_are_retried_on_the_next_export(self):
        guild = _make_guild()
        guild.fetch_member = AsyncMock(side_effect=RuntimeError("unavailable"))
        authors = [_make_author(user_id=i) for i in (42, 43, 42, 43)]
        rendered, _ = self.render(guild, authors)
        self.assertEqual(rendered.count("color: #FFFFFF;"), 4)
        self.assertEqual(guild.fetch_member.await_count, 2)

        self.render(guild, authors)
        self.assertEqual(guild.fetch_member.await_count, 4)
