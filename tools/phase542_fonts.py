"""Bind interface text to imported or embedded outlines independently of the startup font map."""
import io
import struct
from xml.sax.saxutils import escape

from tools import phase52, phase53_fonts
from tools.base_assets import directory_headers, pack
from tools.base_menus import uint30
from tools.phase12 import ROOT
from tools.phase52_coverage import walk
from tools.phase52_terminal import tag
from tools.ui_abc import MovieABC
from tools.ui_swf import movie_data, rect_end, tags, transform


LIB = b"interface/f4ua_fonts.swf"
BOOK = b"interface/book.swf"
PIPBOY = b"interface/pipboymenu.swf"
# Library character IDs, linked to the PC config's family and weight.
ALIASES = {b"$MAIN_Font": 8, b"$MAIN_Font_Bold": 7, b"$BRODY": 7,
           b"$CClub_Font": 8, b"$CClub_Font_Bold": 7, b"$HandwrittenFont": 9,
           b"$Terminal_Font": 6, b"$Papier_font": 20}
SYMBOLS = {6: b"F4UAMono", 7: b"F4UABold", 8: b"F4UARegular", 9: b"F4UAHand", 20: b"F4UAPaper"}
BOOK_FAMILIES = {b"$HandwrittenFont": "Handwritten_Institute", b"$Papier_font": "B_52",
                 b"$MAIN_Font": "Roboto Condensed", b"$Terminal_Font": "Share-TechMono"}
FONTLIB_LINE = b'fontlib "Interface\\f4ua_fonts.swf"\r\n'


def uniform_pipboy_tabs(movie):
    """Enlarge the five primary page labels without touching the subheadings or controls."""
    page_ids = range(45, 50)
    resized = []

    def edit(kind, body, parent):
        if kind == 37 and int.from_bytes(body[:2], "little") in page_ids:
            field = int.from_bytes(body[:2], "little")
            font = rect_end(body, 2) + 2
            family = b"$MAIN_Font_Bold\0"
            height = font + len(family)
            if body[font:height+2] != family + struct.pack("<H", 400):
                raise ValueError("Unexpected source face or size for a Pip-Boy page")
            if field == 45:
                prefix, separator, label = body[:-1].rpartition(b"\0")
                if label != "ПАРАМЕТРИ".encode() or not separator or body[-1:] != b"\0":
                    raise ValueError("Unexpected Pip-Boy stats caption")
                body = prefix + separator + "ПАРАМ".encode() + b"\0"
            resized.append(field)
            return body[:height] + struct.pack("<H", 800) + body[height+2:]  # 40 stage px
        if kind != 82:
            return body
        start = body.index(0, 4) + 1
        abc = MovieABC(body[start:])
        shrink = uint30(abc.qname("TEXTAUTOSZ_SHRINK"))
        fixed = uint30(abc.qname("TEXTAUTOSZ_NONE"))
        setter = b"\x4f" + uint30(abc.qname("setTextAutoSize")) + b"\x02"

        def fixed_size(code, limits):
            # Keep all branch targets, platform-specific metrics and hit bounds.
            before = b"\x66" + shrink + setter
            if code.count(before) != 1 or len(shrink) != len(fixed):
                raise ValueError("Unexpected Pipboy_Header page label autosize call")
            return code.replace(before, b"\x66" + fixed + setter)

        abc.edit_method(605, "1309a4bc63e794e265f39056c99f4a6e7b8442cbbcc5964be3444691bbd5decf", fixed_size)
        return body[:start] + abc.data()

    result = transform(movie, edit)
    if sorted(resized) != list(page_ids):
        raise ValueError("Expected one text field for each primary Pip-Boy page")
    return result


def include_roboto_license(movie):
    # Metadata travels inside the CK payload on every platform. Keep all
    # original DefineFontName attribution bytes, including empty notices.
    license_text = (ROOT / "docs/Roboto-LICENSE.txt").read_text(encoding="utf-8")
    xml = ("<metadata><font family=\"Roboto Condensed\" styles=\"Regular Bold\">"
           "<change>F4UA localization. U+02BC uses the U+2019 outline and advance.</change>"
           "<upstreamLicense>" + escape(license_text) + "</upstreamLicense></font></metadata>")

    def flag(kind, body, parent):
        if kind == 77:
            raise ValueError("Unexpected existing font library metadata")
        if kind == 69:
            return bytes([body[0] | 0x10]) + body[1:]
        return body

    return transform(movie, flag, definitions=tag(77, xml.encode() + b"\0"), before_tag=9)


def linkage(symbols):
    return struct.pack("<H", len(symbols)) + b"".join(
        struct.pack("<H", ident) + symbol + b"\0" for ident, symbol in symbols)


def library(pc_movie):
    seen = []

    def keep(kind, body, parent):
        if kind in (75, 88) and int.from_bytes(body[:2], "little") in SYMBOLS:
            seen.append((kind, int.from_bytes(body[:2], "little")))
            return body
        if kind in (69, 77, 1, 0):  # FileAttributes, Metadata, ShowFrame, End
            return body
        return None

    result = transform(pc_movie, keep, definitions=tag(56, linkage(SYMBOLS.items())), before_tag=1)
    if sorted(seen) != sorted((kind, ident) for kind in (75, 88) for ident in SYMBOLS):
        raise ValueError("Expected one PC outline and one original notice for each exported font")
    return result


def book_markup(body):
    """Resolve the four delivered HTML face attributes before measurement and pagination."""
    start = body.index(0, 4) + 1
    abc = MovieABC(body[start:])
    builtin = "http://adobe.com/AS3/2006/builtin"
    split = uint30(abc.qname("split", builtin, kind=8))
    join = uint30(abc.qname("join", builtin, kind=8))

    def resolve(code, limits):
        # getlocal1; split(attribute); join(replacement); coerce_s; setlocal1
        prefix = bytearray()
        for alias, face in BOOK_FAMILIES.items():
            old = uint30(abc.string_id("face='" + alias.decode() + "'"))
            new = uint30(abc.string_id("face='" + face + "'"))
            prefix.extend(b"\xd1\x2c" + old + b"\x46" + split + b"\x01\x2c" + new +
                          b"\x46" + join + b"\x01\x85\xd5")
        return code[:2] + prefix + code[2:]

    abc.edit_method(213, "2b3347d6215d841a5c521f6456ff942f6a124173a3c16d848a234afbc233825a", resolve)
    return body[:start] + abc.data()


def bind_movie(name, movie, *, aliases=ALIASES, embedded_fonts=None):
    data = movie_data(movie)
    stream = data[rect_end(data, 0) + 4:]
    used = set()
    if name == BOOK:
        used.update(ALIASES[alias] for alias in BOOK_FAMILIES)
    # Pinned top-level game movies have no imported character IDs. Reserve local
    # IDs only after checking the dictionary, including nested sprite definitions.
    for kind, body in walk(stream):
        if kind == 37:
            pos = rect_end(body, 2)
            if body[pos+1] & 128:
                alias = body[pos+2:body.index(0, pos+2)]
                if alias in aliases:
                    if body[pos] & 1 or not body[pos+1] & 1:
                        raise ValueError(f"Unexpected font ID or device-font field in {name!r}")
                    used.add(aliases[alias])
    if not used:
        return movie
    local = {ident: 65000 + ident for ident in sorted(used)}
    if embedded_fonts is None:
        imports = linkage([(target, SYMBOLS[ident]) for ident, target in local.items()])
        record = tag(71, LIB.split(b"/")[1] + b"\0\x01\0" + imports)
    else:
        record = b"".join(tag(kind, struct.pack("<H", target) + embedded_fonts[kind, ident])
                          for ident, target in local.items() for kind in (75, 88))
    if sum(k == 9 for k, _, _ in tags(stream)) != 1:
        raise ValueError("Missing early font import insertion point")
    for kind, body in walk(stream):
        if kind in (57, 71) and body != b"fonts_en.swf\0\x01\0\0\0":
            raise ValueError(f"Unexpected existing import in {name!r}")
        if kind in (2, 14, 20, 22, 32, 36, 37, 39, 46, 75, 83):
            if int.from_bytes(body[:2], "little") in local.values():
                raise ValueError("Imported font ID collides with a movie character")

    def edit(kind, body, parent):
        if kind == 82 and name == BOOK:
            return book_markup(body)
        if kind == 37:
            pos = rect_end(body, 2)
            if body[pos+1] & 128:
                end = body.index(0, pos+2)
                ident = aliases.get(body[pos+2:end])
                if ident is not None:
                    return (body[:pos] + bytes((body[pos] | 1, body[pos+1] & 127)) +
                            struct.pack("<H", local[ident]) + body[end+1:])
        return body

    return transform(movie, edit, definitions=record, before_tag=9)


def pc_documents_and_perks(general):
    """Bind the book and two Brody perk panels inside the movies opened by PC and Xbox."""
    stream = io.BytesIO(general)
    rows = list(phase52.ba2_directory(stream))
    stream.seek(0)
    members = phase52.members(stream)
    data = movie_data(members[phase53_fonts.LIB])
    outlines = {(kind, int.from_bytes(body[:2], "little")): body[2:]
                for kind, body, _ in tags(data, rect_end(data, 0) + 4) if kind in (75, 88)}
    for name in (BOOK, b"interface/examinemenu.swf", b"interface/workshop.swf"):
        aliases = ALIASES if name == BOOK else {b"$BRODY": ALIASES[b"$BRODY"]}
        members[name] = bind_movie(name, members[name], aliases=aliases, embedded_fonts=outlines)
    return pack(stream, list(enumerate(rows)), members)


def playstation(general, stock):
    shared = io.BytesIO(general)
    members = phase52.members(shared)
    members[LIB] = library(members.pop(phase53_fonts.LIB))
    members[phase53_fonts.CONFIG] = FONTLIB_LINE + members[phase53_fonts.CONFIG]
    with stock.open("rb") as source:
        rows = list(phase52.ba2_directory(source))
        for row in rows:
            name = row[0]
            if (name.startswith(b"interface/") and name.count(b"/") == 1 and name.endswith(b".swf")
                    and not name.startswith(b"interface/fonts_")):
                movie = members.get(name) or phase52.extract(source, row)
                updated = bind_movie(name, movie)
                if updated != movie:
                    members[name] = updated
        selected = [(i, r) for i, r in enumerate(rows) if r[0] in members or r[0] == phase53_fonts.LIB]
        # Creation-owned tables carry their original BA2 directory metadata in
        # the general package. The stock base interface has no rows for them.
        base_names = {r[0] for r in rows}
        shared.seek(0)
        extra = [(i, r) for i, r in enumerate(phase52.ba2_directory(shared))
                 if r[0].startswith(b"strings/") and r[0] not in base_names]
        return pack(source, selected, members, renamed_stems={phase53_fonts.LIB: b"f4ua_fonts"},
                    extra_headers=directory_headers(shared, extra))
