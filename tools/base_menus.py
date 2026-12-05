"""Localize the two reviewed stock Scaleform menus for the English-slot PS5 build."""
import html
import struct
import zlib
from collections import Counter

from tools.phase12_inputs import sha

MAIN = b"interface/mainmenu.swf"
SPECIAL = b"interface/specialmenu.swf"
STOCK_SHA = {
    MAIN: "001b3d72f281ceb9732433d4481a730bbe0c311fcbc555ab64688e3eee53059e",
    SPECIAL: "597be0196b1b69940cdf091c54c2300798eecf0f00b529361a7e5681b37844e1",
}
LABELS = {
    MAIN: ("$QUICKSAVE", "$SAVE", "$LOAD", "$INSTALLED CONTENT", "$CREATION CLUB", "$HELP",
           "$SETTINGS", "$QUIT", "$NEW", "$CONTINUE"),
    SPECIAL: ("$RESET", "$ACCEPT"),
}
FORM = ("$REGISTRATION FORM", "$Name:", "$POINTS AVAILABLE", "$SpecialIntroText")


def varint(data, pos):
    number = 0
    for shift in range(0, 35, 7):
        byte = data[pos]
        pos += 1
        number |= (byte & 127) << shift
        if byte < 128:
            return number, pos
    raise ValueError("invalid ABC variable-length integer")


def uint30(number):
    encoded = bytearray()
    while number >= 128:
        encoded.append(128 | (number & 127))
        number >>= 7
    return bytes(encoded) + bytes([number])


def abc_string(value):
    return uint30(len(value)) + value


def registration_hint(abc, string_index):
    # Reviewed onCodeObjCreate in the pinned stock movie. initMenu fills entryList
    # at runtime, including an English-slot description for the player-name row.
    # Insert one display-data assignment after initMenu and before any branches.
    size_pos = 49357
    size, start = varint(abc, size_pos)
    code = abc[start:start + size]
    if sha(code) != "fd0eb21bf93407c4371116c560838fd8291e54668d1450333ed162323cd5c80a":
        raise ValueError("unrecognized registration initializer")
    # this.List_mc.entryList[0].description = intro; indices are stock ABC multinames.
    assign = b"".join((
        b"\xd0",                         # getlocal0 (this)
        b"\x66" + uint30(388),            # getproperty List_mc
        b"\x66" + uint30(205),            # getproperty entryList
        b"\x24\x00",                     # pushbyte 0
        b"\x66" + uint30(857),            # getproperty [index]
        b"\x2c" + uint30(string_index),   # pushstring intro
        b"\x61" + uint30(887),            # setproperty description
    ))
    return abc[:size_pos] + uint30(size + len(assign)) + code[:24] + assign + code[24:] + abc[start + size:]


def menu_abc(abc, name, values, seen):
    if abc[:4] != struct.pack("<HH", 16, 46):
        raise ValueError("unexpected menu ABC version")
    pos = 4
    for _ in range(2):  # signed and unsigned integer pools
        count, pos = varint(abc, pos)
        for _ in range(1, count):
            _, pos = varint(abc, pos)
    doubles, pos = varint(abc, pos)
    pos += 8 * max(0, doubles - 1)
    count_pos = pos
    count, pos = varint(abc, pos)
    # Appending the intro keeps all original pool indices, including control bindings.
    if name == SPECIAL:
        abc = registration_hint(abc, count)
    result = bytearray(abc[:count_pos] + uint30(count + (name == SPECIAL)))
    labels = {key.encode(): key for key in LABELS[name]}
    for _ in range(1, count):
        length, pos = varint(abc, pos)
        value = abc[pos:pos + length]
        pos += length
        if value in labels:
            key = labels[value]
            value = values[key].encode()
            seen[key] += 1
        result.extend(abc_string(value))
    if name == SPECIAL:
        result.extend(abc_string(values["$SpecialIntroText"].encode()))
    return bytes(result) + abc[pos:]


def menu_tags(data, name, values, seen):
    pos = 0
    result = bytearray()
    while pos < len(data):
        start = pos
        header, = struct.unpack_from("<H", data, pos)
        pos += 2
        tag, size = divmod(header, 64)
        if size == 63:
            size, = struct.unpack_from("<I", data, pos)
            pos += 4
        body = data[pos:pos + size]
        pos += size
        if len(body) != size:
            raise ValueError("truncated menu tag")
        changed = body
        if tag == 39:  # DefineSprite has its own tag stream.
            changed = body[:4] + menu_tags(body[4:], name, values, seen)
        elif tag == 82:  # DoABC flags and zero-terminated name precede the ABC.
            offset = body.index(0, 4) + 1
            changed = body[:offset] + menu_abc(body[offset:], name, values, seen)
        elif name == SPECIAL and tag == 37:  # DefineEditText, initial HTML text node
            for key in FORM:
                node = b">" + key.encode() + b"<"
                if node in body:
                    seen[key] += body.count(node)
                    changed = changed.replace(node, b">" + html.escape(values[key], quote=False).encode() + b"<")
        if changed == body:
            result.extend(data[start:pos])
        else:
            long_header = header & 63 == 63 or len(changed) >= 63
            result.extend(struct.pack("<H", tag * 64 + (63 if long_header else len(changed))))
            if long_header:
                result.extend(struct.pack("<I", len(changed)))
            result.extend(changed)
    return bytes(result)


def translate_menu(name, stock, values):
    if sha(stock) != STOCK_SHA[name] or stock[:3] != b"CWS":
        raise ValueError(f"unrecognized stock menu {name!r}")
    data = zlib.decompress(stock[8:])
    if len(data) + 8 != struct.unpack_from("<I", stock, 4)[0]:
        raise ValueError("incorrect SWF length")
    offset = (5 + 4 * (data[0] >> 3) + 7) // 8 + 4  # frame RECT, rate and count
    seen = Counter()
    out = data[:offset] + menu_tags(data[offset:], name, values, seen)
    expected = LABELS[name] + (FORM if name == SPECIAL else ())
    if seen != Counter(expected):
        raise ValueError(f"missing or duplicate menu text in {name!r}")
    return stock[:4] + struct.pack("<I", len(out) + 8) + zlib.compress(out, 9)
