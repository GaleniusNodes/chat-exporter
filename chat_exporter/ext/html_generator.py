import html
import json
import os
import re

from chat_exporter.parse.markdown import ParseMarkdown
from chat_exporter.parse.markdown import bot as mention_bot

dir_path = os.path.abspath(os.path.join((os.path.dirname(os.path.realpath(__file__))), ".."))

PARSE_MODE_NONE = 0
PARSE_MODE_NO_MARKDOWN = 1
PARSE_MODE_MARKDOWN = 2
PARSE_MODE_EMBED = 3
PARSE_MODE_SPECIAL_EMBED = 4
PARSE_MODE_REFERENCE = 5
PARSE_MODE_EMOJI = 6
PARSE_MODE_HTML_SAFE = 7

_PLACEHOLDER = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
_TEMPLATE_PARTS = {}


async def fill_out(guild, base, replacements):
    if not replacements:
        return base

    resolved = {}
    for r in replacements:
        if len(r) == 2:  # default case
            k, v = r
            mode = PARSE_MODE_MARKDOWN
        else:
            k, v, mode = r

        if mode == PARSE_MODE_NONE:
            resolved[k] = str(v or "").strip()
            continue
        if mode == PARSE_MODE_MARKDOWN:
            v = await ParseMarkdown(v, guild, mention_bot).standard_message_flow()
        elif mode == PARSE_MODE_EMBED:
            v = await ParseMarkdown(v, guild, mention_bot).standard_embed_flow()
        elif mode == PARSE_MODE_SPECIAL_EMBED:
            v = await ParseMarkdown(v, guild, mention_bot).special_embed_flow()
        elif mode == PARSE_MODE_REFERENCE:
            v = await ParseMarkdown(v, guild, mention_bot).message_reference_flow()
        elif mode == PARSE_MODE_EMOJI:
            v = await ParseMarkdown(v, guild, mention_bot).special_emoji_flow()
        elif mode == PARSE_MODE_HTML_SAFE:
            v = await ParseMarkdown(v, guild, mention_bot).standard_embed_flow()
            # escape html characters
            v = html.escape(v, quote=True)
            # escape characters that could be used for xss
            v = json.dumps(v, ensure_ascii=False)[1:-1]
        else:
            v = await ParseMarkdown(v, guild, mention_bot).standard_embed_flow()

        resolved[k] = str(v or "").strip()

    # Capturing split alternates literal HTML with field names. Replace
    # only those slots, never placeholder-like text inside a supplied value.
    template = _TEMPLATE_PARTS.get(base)
    parts = template.copy() if template is not None else _PLACEHOLDER.split(base)
    for i in range(1, len(parts), 2):
        key = parts[i]
        parts[i] = resolved[key] if key in resolved else "{{" + key + "}}"
    return "".join(parts)


def read_file(filename):
    with open(filename, "r") as f:
        s = f.read()
    # Only retain the packaged templates, never dynamic HTML passed to fill_out.
    _TEMPLATE_PARTS[s] = _PLACEHOLDER.split(s)
    return s


# MESSAGES
start_message = read_file(dir_path + "/html/message/start.html")
bot_tag = read_file(dir_path + "/html/message/bot-tag.html")
bot_tag_verified = read_file(dir_path + "/html/message/bot-tag-verified.html")
message_content = read_file(dir_path + "/html/message/content.html")
message_reference = read_file(dir_path + "/html/message/reference.html")
message_interaction = read_file(dir_path + "/html/message/interaction.html")
message_pin = read_file(dir_path + "/html/message/pin.html")
message_thread = read_file(dir_path + "/html/message/thread.html")
message_thread_remove = read_file(dir_path + "/html/message/thread_remove.html")
message_thread_add = read_file(dir_path + "/html/message/thread_add.html")
message_reference_unknown = read_file(dir_path + "/html/message/reference_unknown.html")
message_forwarded = read_file(dir_path + "/html/message/forwarded.html")
message_body = read_file(dir_path + "/html/message/message.html")
end_message = read_file(dir_path + "/html/message/end.html")
meta_data_temp = read_file(dir_path + "/html/message/meta.html")

# COMPONENTS
component_button = read_file(dir_path + "/html/component/component_button.html")
component_menu = read_file(dir_path + "/html/component/component_menu.html")
component_menu_options = read_file(dir_path + "/html/component/component_menu_options.html")
component_menu_options_emoji = read_file(dir_path + "/html/component/component_menu_options_emoji.html")

# COMPONENTS V2
component_container = read_file(dir_path + "/html/component/component_container.html")
component_section = read_file(dir_path + "/html/component/component_section.html")
component_text_display = read_file(dir_path + "/html/component/component_text_display.html")
component_thumbnail = read_file(dir_path + "/html/component/component_thumbnail.html")
component_media_gallery = read_file(dir_path + "/html/component/component_media_gallery.html")
component_media_gallery_item = read_file(dir_path + "/html/component/component_media_gallery_item.html")
component_separator = read_file(dir_path + "/html/component/component_separator.html")
component_file = read_file(dir_path + "/html/component/component_file.html")

# EMBED
embed_body = read_file(dir_path + "/html/embed/body.html")
embed_title = read_file(dir_path + "/html/embed/title.html")
embed_description = read_file(dir_path + "/html/embed/description.html")
embed_field = read_file(dir_path + "/html/embed/field.html")
embed_field_inline = read_file(dir_path + "/html/embed/field-inline.html")
embed_footer = read_file(dir_path + "/html/embed/footer.html")
embed_footer_icon = read_file(dir_path + "/html/embed/footer_image.html")
embed_image = read_file(dir_path + "/html/embed/image.html")
embed_thumbnail = read_file(dir_path + "/html/embed/thumbnail.html")
embed_author = read_file(dir_path + "/html/embed/author.html")
embed_author_icon = read_file(dir_path + "/html/embed/author_icon.html")

# REACTION
emoji = read_file(dir_path + "/html/reaction/emoji.html")
custom_emoji = read_file(dir_path + "/html/reaction/custom_emoji.html")

# ATTACHMENT
img_attachment = read_file(dir_path + "/html/attachment/image.html")
img_grid = read_file(dir_path + "/html/attachment/image_grid.html")
img_grid_item = read_file(dir_path + "/html/attachment/image_grid_item.html")
msg_attachment = read_file(dir_path + "/html/attachment/message.html")
audio_attachment = read_file(dir_path + "/html/attachment/audio.html")
video_attachment = read_file(dir_path + "/html/attachment/video.html")

# GUILD / FULL TRANSCRIPT
total = read_file(dir_path + "/html/base.html")

# SCRIPT
fancy_time = read_file(dir_path + "/html/script/fancy_time.html")
channel_topic = read_file(dir_path + "/html/script/channel_topic.html")
channel_subject = read_file(dir_path + "/html/script/channel_subject.html")
