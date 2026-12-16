import asyncio
import datetime
from unittest.mock import MagicMock

import chat_exporter
from chat_exporter.branding import (
    TranscriptMetadata,
    render_brand_css,
    render_brand_footer,
    render_metadata_banner,
)


def test_branding_metadata_escapes_html_and_unsafe_urls():
    meta = TranscriptMetadata(
        ticket_id="<script>alert(1)</script>",
        category="Technical Support",
        status="Closed",
        creator="@alice<img src=x onerror=1>",
        claimer="@staff",
        close_reason="Resolved & verified",
        accent_color="javascript:alert(1)",
        logo_url="javascript:alert(1)",
        brand_url="javascript:alert(1)",
        audience="staff",
    )
    css = render_brand_css(meta)
    assert "#D006FA" in css
    assert "javascript:" not in css

    banner = render_metadata_banner(
        meta,
        channel_name="ticket-123",
        message_count=12,
        participant_count=2,
    )
    assert "<script>" not in banner
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in banner
    assert "Staff Archive" in banner
    assert "12 messages · 2 participants" in banner

    footer = render_brand_footer(meta, "16 December 2026")
    assert "GaleniusNodes" in footer
    assert "javascript:" not in footer


def test_raw_export_includes_galenius_branding():
    guild = MagicMock()
    guild.id = 123
    guild.name = "GaleniusNodes"
    guild.icon = None
    guild.get_member.return_value = None
    guild.get_role.return_value = None
    guild.get_channel.return_value = None

    channel = MagicMock()
    channel.id = 456
    channel.name = "technical-alice"
    channel.topic = None
    channel.guild = guild
    channel.created_at = datetime.datetime(2026, 12, 16, 12, 0, tzinfo=datetime.timezone.utc)

    meta = TranscriptMetadata(
        ticket_id="48291370",
        category="Technical Support",
        status="Closed",
        creator="@alice",
        claimer="@bob",
        closer="@bob",
        close_reason="Issue resolved",
        audience="customer",
    )
    rendered = asyncio.run(
        chat_exporter.raw_export(
            channel=channel,
            messages=[],
            guild=guild,
            ticket_metadata=meta,
            raise_exceptions=True,
        )
    )
    assert "GaleniusNodes" in rendered
    assert "#48291370" in rendered
    assert "Technical Support" in rendered
    assert "Customer Transcript" in rendered
    assert "#D006FA" in rendered
    assert "ko-fi.com/mahtoid" not in rendered
