"""Build only the private PS font-lookup control for the existing shared ESP."""
import io
import struct

from tools import phase52, phase53, phase53_fonts, phase54
from tools.base_assets import pack
from tools.base_menus import MAIN
from tools.base_port import ARCHIVE, BUILD, PLAYSTATION_ARCHIVE
from tools.phase12 import write_atomic
from tools.phase52_terminal import tag
from tools.ui_swf import movie_data, rect_end, tags, transform


def probe(general):
    """CFG depends only on the mapping. LIB depends only on the stock-path library."""
    stream = io.BytesIO(general)
    rows = list(phase52.ba2_directory(stream))
    stream.seek(0)
    members = phase52.members(stream)
    original = members[phase53_fonts.LIB]
    data = movie_data(original)
    copies = []
    for kind, body, _ in tags(data, rect_end(data, 0) + 4):
        if kind not in (75, 88) or body[:2] != b"\x05\0":
            continue
        # The diagnostic face uses exactly the native button glyphs. Give it
        # its own family so the stock English library cannot satisfy the lookup.
        new_id = struct.pack("<H", 21)
        family = b"F4UALibProbe"
        if kind == 75:
            body = new_id + body[2:4] + bytes([len(family)]) + family + body[5+body[4]:]
        else:
            body = new_id + family + body[body.index(0, 2):]
        copies.append(tag(kind, body))
    if len(copies) != 2:
        raise ValueError("Expected native button outlines and attribution")
    members[phase53_fonts.LIB] = transform(original, lambda k,b,p: b, definitions=b"".join(copies), before_tag=76)
    config = members[phase53_fonts.CONFIG]
    members[phase53_fonts.CONFIG] = config.replace(b"validNameChars ",
        b'map "$F4UACfgProbe" = "Controller  Buttons" Normal\r\nvalidNameChars ', 1)
    sample = (b'<p align="left"><font size="20">CFG <font face="$F4UACfgProbe">AB</font>'
              b'   LIB <font face="F4UALibProbe">AB</font></font></p>\0')
    fields = []

    def heading(kind, body, parent):
        if kind == 37 and parent is None and body[:2] == b"\x8d\0":
            start = body.index(b'<p align="left">')
            if phase54.NEWS_HEADING.encode() not in body[start:]:
                raise ValueError("Unexpected news heading in font probe")
            fields.append(141)
            return body[:start] + sample
        return body

    members[MAIN] = transform(members[MAIN], heading)
    if fields != [141]:
        raise ValueError("Missing font probe display")
    return pack(stream, list(enumerate(rows)), members)


if __name__ == "__main__":
    general = phase53.checked(phase54.OUT / "pc/Data" / ARCHIVE, phase54.GENERAL_SHA)
    destination = BUILD / "phase542-developer/font-lookup" / PLAYSTATION_ARCHIVE
    write_atomic(destination, probe(general))
    print(destination)
