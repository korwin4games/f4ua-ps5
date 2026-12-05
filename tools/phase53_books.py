"""Restore F4UA's paper face on its 35 reviewed book descriptions."""
import re

from tools.base_assets import encode_table
from tools.base_plugin import form_id
from tools.base_records import fields, records
from tools.phase511_articles import ARTICLES
from tools.phase511_text import BOOK_FONTS
from tools.phase53_fonts import source
from tools.poc import HEADER, pack_field
from tools.table_syntax import projection
from tools.tables import entries

DL = b"strings/fallout4_en.dlstrings"
PAPER = b" face='$Papier_font'"
SOURCE_SHA = "4bd27de21f24d247fa37dfb5794fd527b9e2594bc604b0b575bed642fa22b30b"


def changes(table):
    descriptions = dict(entries(table, ".dlstrings"))
    originals = dict(entries(source(DL.decode(), SOURCE_SHA), ".dlstrings"))
    edits = {}
    for owner, (fallback, count) in BOOK_FONTS.items():
        form, _, _, _, key = owner
        old = descriptions[key]
        if owner in ARTICLES:
            # The reviewed interview variants retain the two stock paragraphs and page break.
            pages = old.split(b"[pagebreak]")
            if len(pages) != 2 or any(p.count(b"</p>") != 1 for p in pages):
                raise ValueError(f"Unexpected newspaper layout at {form:08X}")
            # Keep the archive's four cover lines, including its title and byline.
            cover = re.sub(rb"<[^>]+>", b"", originals[key].split(b"[pagebreak]")[0])
            lines = [line.strip() for line in cover.splitlines() if line.strip()]
            for approved, archived in zip(ARTICLES[owner][:4], lines, strict=True):
                previous = approved.encode() + b"\r\n"
                if pages[0].count(previous) != 1:
                    raise ValueError(f"Unexpected newspaper cover at {form:08X}")
                pages[0] = pages[0].replace(previous, archived + b"\r\n")
            pages = [re.sub(rb'(<p align="(?:left|center)">)(.*?)</p>',
                            rb"\1<font" + PAPER + b" size='" + size + rb"'>\2</font></p>",
                            page, flags=re.S) for page, size in zip(pages, (b"20", b"16"))]
            new = b"[pagebreak]".join(pages)
        elif fallback:
            new = old.replace(b" face='" + fallback.encode() + b"'", PAPER)
        else:
            new = re.sub(rb"<font (?![^>]*\bface=)", b"<font" + PAPER + b" ", old)
        if new.count(PAPER) != count or projection(old.decode(), delivered=True)[:4] != projection(
                new.decode(), delivered=True)[:4]:
            raise ValueError(f"Unexpected book face or substitutions at {form:08X}")
        edits[form] = old, new
        descriptions[key] = new
    return encode_table(".dlstrings", descriptions), edits


def bind_inline(plugin, edits):
    # All reviewed books belong directly to the top-level BOOK group.
    pos = 0
    while pos < len(plugin):
        sig, size, detail = HEADER.unpack_from(plugin, pos)
        stop = pos + size + (0 if sig == b"GRUP" else HEADER.size)
        if sig == b"GRUP" and detail[:8] == b"BOOK\0\0\0\0":
            break
        pos = stop
    else:
        raise ValueError("Missing BOOK group")
    result = bytearray()
    seen = set()
    for path, sig, header, start, end in records(plugin, pos+HEADER.size, stop):
        form = form_id(header)
        if path or sig != b"BOOK":
            raise ValueError("Unexpected BOOK group member")
        if form not in edits:
            result.extend(plugin[start-HEADER.size:end])
            continue
        before, after = edits[form]
        body = plugin[start:end]
        left, value, right = next((i,j,k) for tag,i,j,k in fields(body) if tag == b"DESC")
        if form in seen or body[value:right] != before + b"\0":
            raise ValueError(f"Unexpected inline BOOK.DESC at {form:08X}")
        seen.add(form)
        body = body[:left] + pack_field(b"DESC", after+b"\0") + body[right:]
        result.extend(HEADER.pack(sig, len(body), header) + body)
    if seen != edits.keys():
        raise ValueError("Missing inline book description")
    return plugin[:pos] + HEADER.pack(b"GRUP", len(result)+HEADER.size, detail) + result + plugin[stop:]
