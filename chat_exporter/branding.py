"""GaleniusNodes transcript branding and ticket metadata helpers."""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from typing import Any, Mapping
from urllib.parse import urlsplit


HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _safe_hex_color(value: str | None, default: str = "#D006FA") -> str:
    if value and HEX_COLOR_RE.match(value.strip()):
        return value.strip()
    return default


def _safe_url(value: str | None) -> str:
    if not value:
        return ""
    cleaned = value.strip()
    parsed = urlsplit(cleaned)
    if parsed.scheme in ("http", "https"):
        return html.escape(cleaned, quote=True)
    if cleaned.startswith("data:image/png;base64,") or cleaned.startswith("data:image/svg+xml;base64,"):
        return html.escape(cleaned, quote=True)
    return ""


@dataclass
class TranscriptMetadata:
    brand_name: str = "GaleniusNodes"
    brand_subtitle: str = "Support Archive"
    brand_url: str = "https://galeniusnodes.com"
    accent_color: str = "#D006FA"
    logo_url: str = ""
    ticket_id: str | None = None
    category: str | None = None
    status: str | None = None
    creator: str | None = None
    claimer: str | None = None
    closer: str | None = None
    opened_at: str | None = None
    closed_at: str | None = None
    elapsed: str | None = None
    close_reason: str | None = None
    audience: str = "customer"
    extra_fields: dict[str, str] = field(default_factory=dict)

    @classmethod
    def coerce(cls, value: TranscriptMetadata | Mapping[str, Any] | None) -> TranscriptMetadata:
        if isinstance(value, cls):
            return value
        if isinstance(value, Mapping):
            known = {f for f in cls.__dataclass_fields__}
            filtered = {k: v for k, v in value.items() if k in known}
            return cls(**filtered)
        return cls()


def render_brand_css(meta: TranscriptMetadata) -> str:
    accent = _safe_hex_color(meta.accent_color)
    return f"""
      :root {{
        --gn-bg: #0b0b10;
        --gn-surface: #14141d;
        --gn-elevated: #1c1c29;
        --gn-border: #2d2d3c;
        --gn-accent: {accent};
        --gn-accent-soft: #e879f9;
        --gn-text: #f4f4f5;
        --gn-muted: #a1a1aa;
      }}

      html, body {{
        background-color: var(--gn-bg) !important;
        color: var(--gn-text) !important;
      }}

      .panel {{
        background-color: var(--gn-surface) !important;
        border-bottom: 1px solid var(--gn-border) !important;
        box-shadow: 0 2px 14px rgba(0, 0, 0, 0.35);
      }}

      .panel__brand {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        margin-right: 14px;
        padding-right: 14px;
        border-right: 1px solid var(--gn-border);
        color: var(--gn-text);
        font-weight: 700;
        letter-spacing: 0.01em;
      }}

      .panel__brand img {{
        width: 22px;
        height: 22px;
        border-radius: 6px;
      }}

      .panel__summary-button {{
        background: var(--gn-elevated) !important;
        border: 1px solid var(--gn-border) !important;
        color: var(--gn-text) !important;
        transition: border-color 0.15s ease, background-color 0.15s ease;
      }}

      .panel__summary-button:hover {{
        border-color: var(--gn-accent) !important;
        background: rgba(208, 6, 250, 0.14) !important;
      }}

      .main {{
        max-width: 1120px;
        margin: 0 auto;
        padding: 0 20px 28px;
      }}

      .gn-banner {{
        background: linear-gradient(135deg, rgba(208, 6, 250, 0.14), rgba(28, 28, 41, 0.96) 45%);
        border: 1px solid var(--gn-border);
        border-left: 4px solid var(--gn-accent);
        border-radius: 14px;
        padding: 20px 24px;
        margin: 18px 0 22px;
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
      }}

      .gn-banner__top {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 14px;
      }}

      .gn-banner__identity {{
        display: flex;
        align-items: center;
        gap: 12px;
      }}

      .gn-banner__logo {{
        width: 40px;
        height: 40px;
        border-radius: 10px;
        border: 1px solid var(--gn-border);
        background: var(--gn-bg);
      }}

      .gn-banner__eyebrow {{
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--gn-accent-soft);
      }}

      .gn-banner__title {{
        font-size: 20px;
        font-weight: 700;
        color: var(--gn-text);
        margin-top: 2px;
      }}

      .gn-banner__badges {{
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
      }}

      .gn-badge {{
        display: inline-flex;
        align-items: center;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        background: var(--gn-elevated);
        border: 1px solid var(--gn-border);
        color: var(--gn-text);
      }}

      .gn-badge--accent {{
        background: rgba(208, 6, 250, 0.18);
        border-color: var(--gn-accent);
        color: #f5d0fe;
      }}

      .gn-badge--staff {{
        background: rgba(245, 158, 11, 0.16);
        border-color: #f59e0b;
        color: #fde68a;
      }}

      .gn-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
        gap: 10px 16px;
        padding-top: 14px;
        border-top: 1px solid var(--gn-border);
      }}

      .gn-field__label {{
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: var(--gn-muted);
      }}

      .gn-field__value {{
        margin-top: 3px;
        font-size: 14px;
        color: var(--gn-text);
        word-break: break-word;
      }}

      .chatlog {{
        background: var(--gn-surface);
        border: 1px solid var(--gn-border);
        border-radius: 14px;
        padding: 12px 8px;
      }}

      .info {{
        display: none;
      }}

      .chatlog__message-container:hover {{
        background-color: rgba(255, 255, 255, 0.03) !important;
      }}

      .chatlog__embed,
      .chatlog__component-container {{
        background-color: var(--gn-elevated) !important;
        border-color: var(--gn-border) !important;
      }}

      .chatlog__component-button:not(a) {{
        cursor: default !important;
        opacity: 0.85;
      }}

      .summary-popout,
      .meta-popout {{
        background-color: var(--gn-elevated) !important;
        border: 1px solid var(--gn-border) !important;
      }}

      .footer {{
        background-color: var(--gn-surface) !important;
        border-top: 1px solid var(--gn-border) !important;
        color: var(--gn-muted) !important;
      }}

      .footer a {{
        color: var(--gn-accent-soft) !important;
      }}

      @media print {{
        .panel, #context-menu, #summary-popout {{
          display: none !important;
        }}
        html, body, .chatlog, .gn-banner {{
          background: #ffffff !important;
          color: #111827 !important;
          box-shadow: none !important;
        }}
      }}
    """


def render_metadata_banner(
    meta: TranscriptMetadata,
    *,
    channel_name: str,
    message_count: int,
    participant_count: int,
    fallback_logo_url: str = "",
) -> str:
    brand_name = html.escape(meta.brand_name or "GaleniusNodes")
    brand_subtitle = html.escape(meta.brand_subtitle or "Support Archive")
    logo = _safe_url(meta.logo_url) or _safe_url(fallback_logo_url)
    logo_html = f'<img class="gn-banner__logo" src="{logo}" alt="{brand_name}" />' if logo else ""

    title_parts = []
    if meta.category:
        title_parts.append(html.escape(meta.category))
    else:
        title_parts.append(f"#{html.escape(channel_name)}")
    if meta.ticket_id and meta.ticket_id != "N/A":
        title_parts.append(f"#{html.escape(str(meta.ticket_id))}")
    title = " · ".join(title_parts)

    badges = []
    if meta.status:
        badges.append(f'<span class="gn-badge gn-badge--accent">{html.escape(meta.status)}</span>')
    audience_label = "Staff Archive" if meta.audience == "staff" else "Customer Transcript"
    audience_cls = "gn-badge gn-badge--staff" if meta.audience == "staff" else "gn-badge"
    badges.append(f'<span class="{audience_cls}">{audience_label}</span>')

    fields: list[tuple[str, str]] = []
    if meta.creator:
        fields.append(("Created by", meta.creator))
    if meta.claimer:
        fields.append(("Assigned to", meta.claimer))
    if meta.closer:
        fields.append(("Closed by", meta.closer))
    if meta.opened_at:
        fields.append(("Opened", meta.opened_at))
    if meta.closed_at:
        fields.append(("Closed", meta.closed_at))
    if meta.elapsed:
        fields.append(("Duration", meta.elapsed))
    if meta.close_reason:
        fields.append(("Reason", meta.close_reason))
    fields.append(("Channel", f"#{channel_name}"))
    fields.append(("Conversation", f"{message_count} messages · {participant_count} participants"))
    for label, value in (meta.extra_fields or {}).items():
        fields.append((str(label), str(value)))

    grid_html = "".join(
        f'<div class="gn-field"><div class="gn-field__label">{html.escape(label)}</div>'
        f'<div class="gn-field__value">{html.escape(value)}</div></div>'
        for label, value in fields
    )

    return (
        '<section class="gn-banner">'
        '<div class="gn-banner__top">'
        f'<div class="gn-banner__identity">{logo_html}'
        f'<div><div class="gn-banner__eyebrow">{brand_name} · {brand_subtitle}</div>'
        f'<div class="gn-banner__title">{title}</div></div></div>'
        f'<div class="gn-banner__badges">{"".join(badges)}</div>'
        "</div>"
        f'<div class="gn-grid">{grid_html}</div>'
        "</section>"
    )


def render_brand_panel_badge(meta: TranscriptMetadata, fallback_logo_url: str = "") -> str:
    brand_name = html.escape(meta.brand_name or "GaleniusNodes")
    brand_url = _safe_url(meta.brand_url)
    logo = _safe_url(meta.logo_url) or _safe_url(fallback_logo_url)
    logo_html = f'<img src="{logo}" alt="{brand_name}" />' if logo else ""
    if brand_url:
        return f'<a class="panel__brand" href="{brand_url}" target="_blank" rel="noopener noreferrer">{logo_html}<span>{brand_name}</span></a>'
    return f'<div class="panel__brand">{logo_html}<span>{brand_name}</span></div>'


def render_brand_footer(meta: TranscriptMetadata, generated_at: str) -> str:
    brand_name = html.escape(meta.brand_name or "GaleniusNodes")
    brand_subtitle = html.escape(meta.brand_subtitle or "Support Archive")
    brand_url = _safe_url(meta.brand_url)
    name_html = (
        f'<a href="{brand_url}" target="_blank" rel="noopener noreferrer">{brand_name}</a>'
        if brand_url
        else brand_name
    )
    return f"{name_html} {brand_subtitle} · Generated on {html.escape(generated_at)}"
