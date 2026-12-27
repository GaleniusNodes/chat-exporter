import html
import re
import traceback
from datetime import datetime
from typing import Any, List, Mapping, Optional, Union

import pytz

from chat_exporter.branding import (
    TranscriptMetadata,
    _safe_hex_color,
    _safe_url,
    render_brand_css,
    render_brand_footer,
    render_brand_panel_badge,
    render_metadata_banner,
)
from chat_exporter.construct.assets.component import Component
from chat_exporter.construct.attachment_handler import AttachmentHandler
from chat_exporter.construct.message import gather_messages
from chat_exporter.ext.cache import cache_scope
from chat_exporter.ext.discord_import import discord
from chat_exporter.ext.discord_utils import DiscordUtils
from chat_exporter.ext.emoji_convert import emoji_session
from chat_exporter.ext.html_generator import (
    PARSE_MODE_HTML_SAFE,
    PARSE_MODE_NONE,
    channel_subject,
    channel_topic,
    fancy_time,
    fill_out,
    meta_data_temp,
    total,
)
from chat_exporter.parse.markdown import pass_bot


class TranscriptDAO:
    html: str

    def __init__(
        self,
        channel: discord.TextChannel,
        limit: Optional[int],
        messages: Optional[List[discord.Message]],
        pytz_timezone,
        military_time: bool,
        fancy_times: bool,
        before: Optional[datetime],
        after: Optional[datetime],
        support_dev: bool,
        bot: Optional[discord.Client],
        attachment_handler: Optional[AttachmentHandler],
        raise_exceptions: bool = False,
        ticket_metadata: Optional[Union[TranscriptMetadata, Mapping[str, Any]]] = None,
    ):
        self.channel = channel
        self.messages = messages
        self.limit = int(limit) if limit is not None else None
        self.military_time = military_time
        self.fancy_times = fancy_times
        self.before = before
        self.after = after
        self.support_dev = support_dev
        self.pytz_timezone = pytz_timezone
        self.attachment_handler = attachment_handler
        self.raise_exceptions = raise_exceptions
        self.ticket_metadata = TranscriptMetadata.coerce(ticket_metadata)

        # This is to pass timezone in to mention.py without rewriting
        setattr(discord.Guild, "timezone", self.pytz_timezone)

        if bot:
            pass_bot(bot)

    async def build_transcript(self):
        with cache_scope():
            message_html, meta_data = await gather_messages(
                self.messages, self.channel.guild, self.pytz_timezone, self.military_time, self.attachment_handler
            )
            await self.export_transcript(message_html, meta_data)
        Component.menu_div_id = 0
        return self

    async def export_transcript(self, message_html: str, meta_data: str):
        guild_icon = (
            self.channel.guild.icon
            if (self.channel.guild.icon and len(self.channel.guild.icon) > 2)
            else DiscordUtils.default_avatar
        )

        guild_name = html.escape(self.channel.guild.name)

        timezone = pytz.timezone(self.pytz_timezone)
        if self.military_time:
            time_now = datetime.now(timezone).strftime("%e %B %Y at %H:%M:%S (%Z)")
        else:
            time_now = datetime.now(timezone).strftime("%e %B %Y at %I:%M:%S %p (%Z)")

        meta_data_html_chunks: List[str] = []
        for data in meta_data:
            creation_time = meta_data[int(data)][1].astimezone(timezone).strftime("%b %d, %Y")
            joined_time = (
                meta_data[int(data)][5].astimezone(timezone).strftime("%b %d, %Y")
                if meta_data[int(data)][5]
                else "Unknown"
            )

            pattern = r"^#\d{4}"
            discrim = str(meta_data[int(data)][0][-5:])
            user = str(meta_data[int(data)][0])

            meta_data_html_chunks.append(
                await fill_out(
                    self.channel.guild,
                    meta_data_temp,
                    [
                        ("USER_ID", str(data), PARSE_MODE_NONE),
                        ("USERNAME", user[:-5] if re.match(pattern, discrim) else user, PARSE_MODE_NONE),
                        ("DISCRIMINATOR", discrim if re.match(pattern, discrim) else ""),
                        ("BOT", str(meta_data[int(data)][2]), PARSE_MODE_NONE),
                        ("CREATED_AT", str(creation_time), PARSE_MODE_NONE),
                        ("JOINED_AT", str(joined_time), PARSE_MODE_NONE),
                        ("GUILD_ICON", str(guild_icon), PARSE_MODE_NONE),
                        ("DISCORD_ICON", str(DiscordUtils.logo), PARSE_MODE_NONE),
                        ("MEMBER_ID", str(data), PARSE_MODE_NONE),
                        ("USER_AVATAR", str(meta_data[int(data)][3]), PARSE_MODE_NONE),
                        ("DISPLAY", str(meta_data[int(data)][6]), PARSE_MODE_NONE),
                        ("MESSAGE_COUNT", str(meta_data[int(data)][4]), PARSE_MODE_NONE),
                    ],
                )
            )

        meta_data_html = "".join(meta_data_html_chunks)

        if self.military_time:
            channel_creation_time = self.channel.created_at.astimezone(timezone).strftime("%b %d, %Y (%H:%M:%S)")
        else:
            channel_creation_time = self.channel.created_at.astimezone(timezone).strftime("%b %d, %Y (%I:%M:%S %p)")

        raw_channel_topic = (
            self.channel.topic if isinstance(self.channel, discord.TextChannel) and self.channel.topic else ""
        )

        channel_topic_html = ""
        if raw_channel_topic:
            channel_topic_html = await fill_out(
                self.channel.guild, channel_topic, [("CHANNEL_TOPIC", html.escape(raw_channel_topic))]
            )

        limit = "start"
        if self.limit is not None:
            limit = f"latest {self.limit} messages"

        subject = await fill_out(
            self.channel.guild,
            channel_subject,
            [
                ("LIMIT", limit, PARSE_MODE_NONE),
                ("CHANNEL_NAME", self.channel.name),
                ("RAW_CHANNEL_TOPIC", str(raw_channel_topic)),
            ],
        )

        sd = (
            ('<div class="meta__support">    <a href="https://ko-fi.com/mahtoid">DONATE</a></div>')
            if self.support_dev
            else ""
        )

        _fancy_time = ""

        if self.fancy_times:
            if self.military_time:
                time_format = "HH:mm"
            else:
                time_format = "hh:mm A"

            _fancy_time = await fill_out(
                self.channel.guild,
                fancy_time,
                [("TIME_FORMAT", time_format, PARSE_MODE_NONE), ("TIMEZONE", str(self.pytz_timezone), PARSE_MODE_NONE)],
            )

        brand_css = render_brand_css(self.ticket_metadata)
        brand_banner = render_metadata_banner(
            self.ticket_metadata,
            channel_name=self.channel.name,
            message_count=len(self.messages),
            participant_count=len(meta_data),
            fallback_logo_url=str(guild_icon),
        )
        brand_panel_badge = render_brand_panel_badge(
            self.ticket_metadata,
            fallback_logo_url=str(guild_icon),
        )
        brand_footer = render_brand_footer(self.ticket_metadata, str(time_now))
        theme_color = _safe_hex_color(self.ticket_metadata.accent_color)
        brand_logo_url = _safe_url(self.ticket_metadata.logo_url) or _safe_url(str(guild_icon))

        self.html = await fill_out(
            self.channel.guild,
            total,
            [
                ("SERVER_NAME", f"{guild_name}"),
                ("GUILD_ID", str(self.channel.guild.id), PARSE_MODE_NONE),
                ("SERVER_AVATAR_URL", str(guild_icon), PARSE_MODE_NONE),
                ("CHANNEL_NAME", f"{self.channel.name}"),
                ("MESSAGE_COUNT", str(len(self.messages)), PARSE_MODE_NONE),
                ("MESSAGES", message_html, PARSE_MODE_NONE),
                ("META_DATA", meta_data_html, PARSE_MODE_NONE),
                ("DATE_TIME", str(time_now)),
                ("SUBJECT", subject, PARSE_MODE_NONE),
                ("CHANNEL_CREATED_AT", str(channel_creation_time), PARSE_MODE_NONE),
                ("CHANNEL_TOPIC", str(channel_topic_html), PARSE_MODE_NONE),
                ("CHANNEL_ID", str(self.channel.id), PARSE_MODE_NONE),
                ("MESSAGE_PARTICIPANTS", str(len(meta_data)), PARSE_MODE_NONE),
                ("FANCY_TIME", _fancy_time, PARSE_MODE_NONE),
                ("SD", sd, PARSE_MODE_NONE),
                ("SERVER_NAME_SAFE", f"{guild_name}", PARSE_MODE_HTML_SAFE),
                ("CHANNEL_NAME_SAFE", f"{html.escape(self.channel.name)}", PARSE_MODE_HTML_SAFE),
                ("THEME_COLOR", theme_color, PARSE_MODE_NONE),
                ("BRAND_LOGO_URL", brand_logo_url, PARSE_MODE_NONE),
                ("BRAND_CSS", brand_css, PARSE_MODE_NONE),
                ("BRAND_BANNER", brand_banner, PARSE_MODE_NONE),
                ("BRAND_PANEL_BADGE", brand_panel_badge, PARSE_MODE_NONE),
                ("BRAND_FOOTER", brand_footer, PARSE_MODE_NONE),
            ],
        )


class Transcript(TranscriptDAO):
    async def export(self):
        # Only history exports have no selection. An explicitly empty selection
        # must never expand into a request for the entire channel.
        if self.messages is not None:
            if not self.after:
                self.messages = self.messages[::-1]
        elif self.limit == 0:
            self.messages = []
        else:
            self.messages = [
                message
                async for message in self.channel.history(
                    limit=self.limit,
                    before=self.before,
                    after=self.after,
                )
            ]
            if not self.after:
                self.messages.reverse()

        try:
            async with emoji_session():
                return await super().build_transcript()
        except Exception:
            self.html = "Whoops! Something went wrong..."
            traceback.print_exc()
            print("Please send a screenshot of the above error to https://www.github.com/mahtoid/DiscordChatExporterPy")
            if self.raise_exceptions:
                raise
            return self
