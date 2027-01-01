"""RC4: draw an eight-direction text silhouette, independent of GFx shadow filters.

Only called on the authenticated H3 HUD. Keep the two named live fields on top.
The anonymous placements reuse their definitions and matrices, with RGB multiplied
by zero. A display-only listener mirrors changes without touching gameplay.
"""
import struct

from tools import phase542_subtitles as sub, ui_swf
from tools.base_menus import uint30 as u, varint
from tools.phase12_inputs import sha
from tools.run_profile import require
from tools.ui_abc import MovieABC

OFFSETS = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))
# CXFORMWITHALPHA: no add, multiply, 10 bits, 0/0/0/256, two pad bits.
BLACK = ((0b011010 << 42) | (256 << 2)).to_bytes(6, "big")
METHOD = "f4uaSyncSubtitleEdges"


def symbol(body):
    pos = 2
    for _ in range(int.from_bytes(body[:2], "little")):
        fid, = struct.unpack_from("<H", body, pos)
        end = body.index(0, pos + 2)
        if fid == sub.SUBTITLES:
            yield body[pos+2:end].decode()
        pos = end + 1
    require(pos == len(body), "invalid SymbolClass")


def identify(abc, link):
    matches = []
    for name, info in abc.layout()[2].items():
        kind, args = abc.names[name]
        if kind == 7:
            package = abc.strings[abc.ns[args[0]][1]]
            if ".".join(filter(None, (package, abc.strings[args[1]]))) == link:
                matches.append(info)
    require(len(matches) == 1, "missing or ambiguous subtitle class: " + link)
    return matches[0]


def handler(abc):
    # Locals 0=this, 1=event, 2=original, 3=black copy. All joins have empty stack.
    def prop(op, name):
        return bytes([op]) + u(abc.qname(name))

    def get(name):
        return prop(0x66, name)

    def put(name):
        return prop(0x61, name)

    def skip(op, block):
        return bytes([op]) + len(block).to_bytes(3, "little", signed=True) + block

    def push(n):
        return bytes((0x24, n & 255))

    def mirror(key, value):
        # Avoid repeatedly invalidating layout on idle frames.
        return (b"\xd3" + get(key) + value +
                skip(0x13, b"\xd3" + value + put(key)))

    count = len(OFFSETS) * len(sub.FIELDS)
    code = b"\xd0\x30\xd0" + get("numChildren") + push(count + 2) + skip(0x13, b"\x47")
    for index in range(2):
        code += b"\xd0" + push(count + index) + prop(0x46, "getChildAt") + b"\x01\x82\xd6"
        field = sub.FIELDS[575 + index][1].decode()
        code += b"\xd2" + get("name") + b"\x2c" + u(abc.string_id(field)) + skip(0x13, b"\x47")
        for i, (dx, dy) in enumerate(OFFSETS):
            code += b"\xd0" + push(index * 8 + i) + prop(0x46, "getChildAt") + b"\x01\x82\xd7"
            code += mirror("mouseEnabled", b"\x27")
            code += mirror("visible", b"\xd2" + get("visible"))
            update = b""
            for key in ("alpha", "width", "height"):
                update += mirror(key, b"\xd2" + get(key))
            for key, amount in (("x", dx), ("y", dy)):
                update += mirror(key, b"\xd2" + get(key) + push(amount) + b"\xa0")
            # Avoid re-parsing HTML every frame. Clear the old text on empty lines too.
            change = b"\xd3\xd2" + get("htmlText") + put("htmlText")
            update += b"\xd3" + get("text") + b"\xd2" + get("text") + skip(0x13, change)
            update += mirror("scrollV", b"\xd2" + get("scrollV"))
            code += b"\xd2" + get("visible") + skip(0x12, update)
    return code + b"\x47"


def install_listener(raw, link):
    abc = MovieABC(raw)
    require(METHOD not in abc.strings, "duplicate subtitle listener")
    init, _, _ = identify(abc, link)
    original = {i: code for i, _, _, _, code, _ in abc.bodies()}
    require(init in original and original[init].endswith(b"\x47"), "unexpected subtitle constructor")
    # Record possible filter references in the original code. Pool membership
    # alone does not establish that an assignment executes on a live field.
    hints = sorted(set(abc.strings) & {"filters", "DropShadowFilter", "GlowFilter",
                                     "shadowStyle", "TextFieldEx", "setTextFilters"})
    # Candidate setproperty/initproperty operands for local disassembly.
    # A byte match can fall inside another operand, so report leads only.
    patterns = [bytes([op]) + u(i) for i, entry in enumerate(abc.names)
                if entry and entry[0] in (7, 9) and
                abc.strings[entry[1][1 if entry[0] == 7 else 0]] in ("filters", "shadowStyle")
                for op in (0x61, 0x68)]
    leads = [i for i, body in original.items() if any(p in body for p in patterns)]
    name = abc.qname(METHOD)
    hook = (b"\xd0\x2c" + u(abc.string_id("enterFrame")) + b"\xd0\x66" + u(name)
            + b"\x4f" + u(abc.qname("addEventListener")) + b"\x02")

    def insert(code, limits):
        limits[0] = max(3, limits[0])
        return code[:-1] + hook + b"\x47"

    abc.edit_method(init, sha(original[init]), insert)
    pos, (index, start, end), _ = abc.layout()
    _, a, b = identify(abc, link)
    scope = next(l[2] for i, _, _, l, _, _ in abc.bodies() if i == init)
    code = handler(abc)
    signature = b"\x01\x00\x00\x00\x00"  # one untyped event parameter
    trait = u(name) + b"\x01\x00" + u(index)
    body = u(index) + b"\x03\x04" + u(scope) + u(scope+1) + u(len(code)) + code + b"\0\0"
    n, tail = varint(abc.rest, pos)
    traits, first = varint(abc.rest, a)
    abc.rest = (u(index+1) + abc.rest[start:end] + signature + abc.rest[end:a] +
                u(traits+1) + abc.rest[first:b] + trait + abc.rest[b:pos] +
                u(n+1) + abc.rest[tail:] + body)
    result = abc.data()
    check = MovieABC(result)
    updated = {i: c for i, _, _, _, c, _ in check.bodies()}
    require(updated == {**original, init: original[init][:-1] + hook + b"\x47", index: code},
            "unexpected HUD method changes")
    return result, dict(symbol=link, constructor=init, handler=index, filter_symbols=hints,
                        possible_filter_writes=leads, original_constructor_sha256=sha(original[init]))


def tag(kind, data):
    return struct.pack("<HI", kind * 64 + 63, len(data)) + data


def layers(sprite, old):
    require(sprite[2:4] == b"\1\0", "expected one subtitle frame")
    copies, live, rest = [], [], []
    for kind, data, raw in ui_swf.tags(sprite, 4):
        if kind != 70:
            require(kind not in (4, 5, 26, 28, 94), "unexpected subtitle depth change")
            rest.append(raw)
            continue
        depth, fid = struct.unpack_from("<HH", data, 2)
        require(data[:2] == b"\x26\1" and fid in sub.FIELDS and
                depth == sub.FIELDS[fid][0] == len(live)+1, "unexpected subtitle layer")
        suffix = sub.FIELDS[fid][1] + b"\0" + old
        require(data.endswith(suffix), "unexpected H3 subtitle filter")
        matrix = data[6:-len(suffix)]
        require(matrix, "missing subtitle matrix")
        for _ in OFFSETS:
            copies.append(tag(26, b"\x0e" + struct.pack("<HH", len(copies)+1, fid) + matrix + BLACK))
        live.append(tag(26, b"\x26" + struct.pack("<H", 16+depth) + data[4:-len(old)]))
    require(len(live) == 2, "missing subtitle layer")
    return sprite[:4] + b"".join(copies + live + rest)


def apply(movie, old):
    data = ui_swf.movie_data(movie)
    start = ui_swf.rect_end(data, 0) + 4
    tags = list(ui_swf.tags(data, start))
    links = [s for k, b, _ in tags if k == 76 for s in symbol(b)]
    require(len(links) == 1 and links[0], "expected a unique HUD class for sprite 577")
    output, edits = [], []
    for k, b, raw in tags:
        if k == 82:
            pos = b.index(0, 4)+1
            updated, report = install_listener(b[pos:], links[0])
            raw = tag(k, b[:pos] + updated)
            edits.append(k)
        elif k == 39 and b[:2] == struct.pack("<H", sub.SUBTITLES):
            raw = tag(k, layers(b, old))
            edits.append(k)
        output.append(raw)
    require(sorted(edits) == [39, 82], "unexpected HUD layout")
    return data[:start] + b"".join(output), report
