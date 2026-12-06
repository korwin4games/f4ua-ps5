"""Put one native outer glow on each text placement in HUDMenu's Subtitles sprite."""
import struct

from tools.ui_swf import transform


HUD = b"interface/hudmenu.swf"
SUBTITLES = 577
FIELDS = {575: (1, b"SubtitleText_tf"), 576: (2, b"SpeakerName_tf")}
# FILTERLIST count, GlowFilter, black RGBA, symmetric 16.16 blur, 8.8 strength,
# composite original glyph and one pass. The HUD stage is authored at 1280x720.
OUTLINE = struct.pack("<BB4BIIHB", 1, 2, 0, 0, 0, 255, 2 << 16, 2 << 16, 8 << 8, 0x21)


def outline(movie):
    seen = []

    def edit(kind, body, parent):
        if parent == SUBTITLES and kind in (26, 70):
            if kind != 26 or body[0] != 0x26:  # Named PlaceObject2, character and matrix only.
                raise ValueError("Unexpected subtitle placement or existing filter")
            depth, ident = struct.unpack_from("<HH", body, 1)
            if ident not in FIELDS or depth != FIELDS[ident][0] or not body.endswith(FIELDS[ident][1] + b"\0"):
                raise ValueError("Unexpected field in HUD subtitle sprite")
            seen.append(ident)
            # PlaceObject3 adds one flag byte after the original flags. Its
            # filter list follows the existing matrix and null-terminated name.
            return 70, body[:1] + b"\x01" + body[1:] + OUTLINE
        return body

    result = transform(movie, edit)
    if sorted(seen) != sorted(FIELDS):
        raise ValueError("Missing or duplicate HUD subtitle text placement")
    return result
