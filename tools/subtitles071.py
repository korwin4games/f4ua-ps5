"""Enlarge only the dialogue text in the H3 HUD. Preserve both glyph fills."""
import struct

from tools import integrated070 as h3, phase542_subtitles as sub, ui_swf
from tools.phase12_inputs import sha
from tools.run_profile import require

# RC3: one outer DropShadowFilter with zero angle and distance. Two
# equal-radius passes, composite source, no knockout or inner shadow.
# Use a single filter so the second pass cannot displace the glyph fill.
EDGE = struct.pack("<BB4BIIiiHB", 1, 0, 0, 0, 0, 255, 4 << 16, 4 << 16,
                   0, 0, 16 << 8, 0x22)


def resize(movie, restore=None):
    heights = []

    def edit(kind, body, parent):
        if kind != 37 or body[:2] != struct.pack("<H", 575):
            return body
        require(len(body) > 2, "missing subtitle bounds")
        pos = ui_swf.rect_end(body, 2)
        require(len(body) >= pos + 2, "truncated subtitle flags")
        flags, flags2 = body[pos:pos+2]
        require(flags & 1 or flags2 & 128, "subtitle field has no explicit font")
        pos += 2 + (2 if flags & 1 else 0)  # flags and optional FontID
        if flags2 & 128:
            pos = body.index(b"\0", pos) + 1
        require(len(body) >= pos + 3, "missing subtitle height")
        old = int.from_bytes(body[pos:pos+2], "little")
        new = (old * 11 + 5) // 10 if restore is None else restore
        require(0 < old and 0 < new <= 65535 and old != new, "invalid font height")
        heights.append((old, new))
        return body[:pos] + struct.pack("<H", new) + body[pos+2:]

    result = ui_swf.transform(movie, edit)
    require(len(heights) == 1, "missing or duplicate dialogue definition")
    return result, heights[0]


def patch(movie):
    outlined = h3.glow(movie, h3.STRONG, EDGE)
    final, (before, after) = resize(outlined)
    reverted, measured = resize(final, before)
    require(measured == (after, before), "subtitle size readback mismatch")
    reverted = h3.glow(reverted, EDGE, h3.STRONG)
    # A changed tag may switch from short to long header. Compare tag payloads.
    def snapshot(raw):
        data = ui_swf.movie_data(raw)
        start = ui_swf.rect_end(data, 0) + 4
        return data[:start], [(kind, body) for kind, body, _ in ui_swf.tags(data, start)]
    require(snapshot(reverted) == snapshot(movie), "unexpected HUD changes")
    return final, dict(before_twips=before, after_twips=after, outline=EDGE.hex(),
                       before_sha256=sha(movie), after_sha256=sha(final))
