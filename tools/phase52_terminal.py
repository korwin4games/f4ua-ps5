"""Bind the terminal's timeline fields directly to a single licensed outline font."""
import struct
import subprocess
from pathlib import Path

from tools.base_menus import uint30
from tools.phase12_inputs import file_sha, sha
from tools.phase51_ui import MOVIES
from tools.terminal_glyphs import CELL, LETTERS, REQUIRED, glyph
from tools.ui_abc import MovieABC
from tools.ui_font_audit import faces
from tools.ui_swf import rect_end, transform

FONT_SHA = "a0bf60ef0f83c5ed4d7a75d45838548b1f6873372dfac88f71804491898d138f"
LICENSE_SHA = "30f0c136e3c88e422d0791acd97238870f9054a9729bc34cf2ff0d4ed8cac4ad"
FACE = b"F4UA Vault Mono"
FONT_ID = 23
FIELDS = {3, 8, 13, 14, 15, 16, 19, 20, 21}
MARKER = "F4UA 52 / LAMP CHECK"
DELIVERY_MARKER = "F4UA 52 / MOVIE PRESENT"
HEADER_SETTER = "c44a5245a72ab3a877e1d0601827703e073af4e3a61f1627e3525eb73db4aaa3"


def tag(kind, body):
    return struct.pack("<HI", kind * 64 + 63, len(body)) + body


def make_font(font, license_path, stock_lib, java):
    if file_sha(font) != FONT_SHA or file_sha(license_path) != LICENSE_SHA:
        raise ValueError("expected JetBrains Mono Regular v2.304 and its upstream OFL.txt")
    original = next(g for n, _, g in faces(stock_lib) if n == "Share-TechMono Regular")
    # The localized TERM corpus contains five numero signs absent from stock.
    required = REQUIRED + "№"
    requested = sorted(set(original) | set(required))
    points = subprocess.check_output([
        str(java), "-Djava.awt.headless=true", str(Path(__file__).with_name("TerminalOutlines.java")),
        str(font), ",".join(f"{ord(c):x}" for c in requested)], text=True)
    shapes, bounds, offsets, codes, advances = bytearray(), bytearray(), [], [], []
    for line in points.splitlines():
        code, *paths = line.split(" /")
        ch = chr(int(code, 16))
        contours = [[tuple(map(int, pt.split(","))) for pt in path.split()] for path in paths]
        shape, rect = glyph(contours) if contours else (b"\0\0", b"\x08\0")
        if ch in required and not contours:
            raise ValueError(f"missing terminal outline U+{ord(ch):04X}")
        codes.append(ord(ch))
        offsets.append(len(shapes))
        shapes.extend(shape)
        bounds.extend(rect)
        advances.append(0 if ch in original and original[ch][1] == 0 else CELL)
    if not set(map(ord, required)).issubset(codes):
        raise ValueError("licensed font does not cover all required characters")
    n = len(codes)
    offsets.append(len(shapes))
    body = (struct.pack("<HBBB", FONT_ID, 0x8c, 0, len(FACE)) + FACE +
            struct.pack("<H", n) + struct.pack(f"<{n+1}I", *(x + 4*(n+1) for x in offsets)) +
            shapes + struct.pack(f"<{n}H", *codes) + struct.pack("<hhh", 17510, 4096, 1024) +
            struct.pack(f"<{n}h", *advances) + bounds + b"\0\0")
    notice = struct.pack("<H", FONT_ID) + FACE + b"\0" + license_path.read_bytes() + b"\0"
    return tag(75, body) + tag(88, notice)


def set_specimen(abc, index, digest, text):
    def replace(code, limits):
        return code[:3] + b"\x2c" + uint30(abc.string_id(text)) + code[4:]
    abc.edit_method(index, digest, replace)


def delivery_probe(stock):
    if sha(stock) != MOVIES["terminalmenu"]:
        raise ValueError("unreviewed terminal movie")
    def edit(kind, body, parent):
        if kind != 82:
            return body
        start = body.index(0, 4) + 1
        abc = MovieABC(body[start:])
        set_specimen(abc, 325, HEADER_SETTER, DELIVERY_MARKER)
        return body[:start] + abc.data()
    return transform(stock, edit)


def diagnostic_text(abc):
    # Keep the header on the stock alias for an ASCII-only delivery control.
    # Use separate fields so a single-line welcome field cannot hide the lower case.
    for index, digest, text in (
        (325, HEADER_SETTER, MARKER),
        (326, "8c569a96b8da864e947c52b9f210b8375b256862c2a8ed962072ccf69a99fa38",
         LETTERS + " ' ’ ʼ"),
    ):
        set_specimen(abc, index, digest, text)
    def body_sample(code, limits):
        prefix = LETTERS.lower() + " ' ’ ʼ\n"
        return b"\x2c" + uint30(abc.string_id(prefix)) + b"\xd1\xa0\x85\xd5" + code
    abc.edit_method(327, "80c8b49331b2e338c651b65401df7b6aef6ff42c57f7c7a49f72c9e502816c13",
                    body_sample)


def terminal(stock, font_tags, attempts, diagnostic=False):
    if sha(stock) != MOVIES["terminalmenu"]:
        raise ValueError("unreviewed terminal movie")
    seen = set()

    def edit(kind, body, parent):
        if kind == 82 and diagnostic:
            start = body.index(0, 4) + 1
            abc = MovieABC(body[start:])
            diagnostic_text(abc)
            return body[:start] + abc.data()
        if kind != 37:
            return body
        field = int.from_bytes(body[:2], "little")
        pos = rect_end(body, 2)
        alias = b"$Terminal_Font\0"
        if field not in FIELDS or body[pos+2:pos+2+len(alias)] != alias:
            raise ValueError("unexpected terminal field")
        seen.add(field)
        if diagnostic and field == 13:
            return body
        # HasFont + UseOutlines; remove HasFontClass and its runtime alias.
        flags = bytes([body[pos] | 1, (body[pos+1] & 0x7f) | 1])
        body = body[:pos] + flags + struct.pack("<H", FONT_ID) + body[pos+2+len(alias):]
        if field == 21:
            body = body.replace(b"$AttemptsRemaining:", attempts.encode())
        return body

    result = transform(stock, edit, definitions=font_tags, before_tag=71)
    if seen != FIELDS:
        raise ValueError("missing terminal field")
    return result
