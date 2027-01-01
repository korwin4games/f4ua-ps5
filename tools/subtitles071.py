"""Enlarge only the dialogue text in the H3 HUD. Preserve both glyph fills."""
import struct
import zlib

from tools import integrated070 as h3, phase542_subtitles as sub, subtitle_edges, ui_swf
from tools.phase12_inputs import sha
from tools.run_profile import require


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
    sized, (before, after) = resize(movie)
    reverted, measured = resize(sized, before)
    require(measured == (after, before), "subtitle size readback mismatch")
    # transform may change short tag headers into long ones.
    def snapshot(raw):
        data = ui_swf.movie_data(raw)
        start = ui_swf.rect_end(data, 0) + 4
        return data[:start], [(k, b) for k, b, _ in ui_swf.tags(data, start)]
    require(snapshot(reverted) == snapshot(movie), "unexpected size delta")
    data, report = subtitle_edges.apply(sized, h3.STRONG)
    final = b"CWS" + sized[3:4] + struct.pack("<I", 8 + len(data)) + zlib.compress(data, 9)
    require(ui_swf.movie_data(final) == data, "invalid RC4 HUD")
    return final, dict(before_twips=before, after_twips=after, outline="eight-black-copies",
                       offsets=subtitle_edges.OFFSETS, abc=report,
                       before_sha256=sha(movie), after_sha256=sha(final))
