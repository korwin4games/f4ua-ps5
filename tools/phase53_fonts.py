"""Use the typefaces assigned by F4UA's English-language font configuration."""
import os
from pathlib import Path
import re
import struct
import subprocess

from tools.phase12 import ROOT
from tools.phase12_inputs import sha
from tools.phase52_terminal import FONT_ID, tag
from tools.terminal_glyphs import REQUIRED
from tools.ui_swf import movie_data, rect_end, tags, transform

LIB = b"interface/fonts_en.swf"
CONFIG = b"interface/fontconfig.txt"
LIB_SHA = "05464e2cf7a7448307e92e0698edc83c9c85f671dc112a890a22a41484b891e0"
CONFIG_SHA = "a9eb86764aa93adcc1653dc3efc7bb728bd6e12494ff176460ee4b232224f60b"
NOTICE_SHA = "9b5ef8efb9b9acc16a9e2481d9300083d49d6d20bf49b95c85b41b7738dc28cf"
TEXT_IDS = {6, 7, 8, 9, 20}  # terminal, bold, regular, handwritten and printed paper


def source(member, digest):
    archive = ROOT.parent / "F4UA.7z"
    if ROOT.parent.name == "local" and not archive.is_file():
        archive = ROOT.parents[2] / archive.name
    path = Path(os.getenv("F4UA_ARCHIVE", archive))
    data = subprocess.check_output(["tar", "-xOf", str(path), member])
    if sha(data) != digest:
        raise ValueError(f"Unrecognized F4UA source: {member}")
    return data


def with_apostrophe(body):
    """Insert U+02BC in code order using this face's own U+2019 outline and metrics."""
    header = 5 + body[4]
    n, = struct.unpack_from("<H", body, header)
    start = header + 2
    flags = body[2]
    if flags & 0x84 != 0x84:
        raise ValueError("Expected a laid-out wide-code DefineFont3")
    offset_type = "I" if flags & 8 else "H"
    offsets = struct.unpack_from(f"<{n+1}{offset_type}", body, start)
    pos = start + offsets[-1]
    codes = struct.unpack_from(f"<{n}H", body, pos)
    pos += n * 2
    metrics = body[pos:pos+6]
    advances = struct.unpack_from(f"<{n}h", body, pos+6)
    pos += 6 + 2*n
    glyphs = {}
    for i, code in enumerate(codes):
        end = rect_end(body, pos)
        glyphs[code] = (body[start+offsets[i]:start+offsets[i+1]], advances[i], body[pos:end])
        pos = end
    if len(glyphs) != n or 0x2bc in glyphs or len(glyphs[0x2019][0]) <= 2:
        raise ValueError("Unexpected apostrophe source")
    glyphs[0x2bc] = glyphs[0x2019]
    codes = sorted(glyphs)
    n = len(codes)
    shapes, advances, bounds = zip(*(glyphs[c] for c in codes))
    offsets = [4*(n+1)]
    for shape in shapes:
        offsets.append(offsets[-1] + len(shape))
    return (body[:2] + bytes([flags | 8]) + body[3:header] + struct.pack("<H", n) +
            struct.pack(f"<{n+1}I", *offsets) + b"".join(shapes) + struct.pack(f"<{n}H", *codes) +
            metrics + struct.pack(f"<{n}h", *advances) + b"".join(bounds) + body[pos:])


def assets(stock_library, stock_config):
    library = movie_data(source("Interface/fonts_en.swf", LIB_SHA))
    config = source("Interface/FontConfig.txt", CONFIG_SHA).decode("utf-8-sig")
    definitions = {}
    for kind, body, _ in tags(library, rect_end(library, 0)+4):
        ident = int.from_bytes(body[:2], "little")
        if ident in TEXT_IDS and kind in (75, 88):
            definitions[kind, ident] = with_apostrophe(body) if kind == 75 else body

    def edit(kind, body, parent):
        ident = int.from_bytes(body[:2], "little")
        if ident in TEXT_IDS and kind == 73:
            return None  # stock alignment zones are indexed by the old glyph order
        return definitions.get((kind, ident), body)

    paper = b"".join(tag(k, definitions[k, 20]) for k in (75, 88))
    updated = transform(stock_library, edit, definitions=paper, before_tag=76)
    # Retain the native font libraries, controller bindings and complete input alphabets.
    # Copy the active text aliases from F4UA, including the paper face absent in stock.
    mappings = dict(re.findall(r'^(map "\$[^"]+") (= [^\r\n]+)', config, re.M))
    lines = stock_config.decode("utf-8-sig").splitlines()
    for i, line in enumerate(lines):
        if line.startswith('map "'):
            key = line.partition(" =")[0]
            lines[i] = key + " " + mappings[key]
        elif line.startswith(("validNameChars ", "validBookChars ")):
            lines[i] = line[:-1] + "".join(c for c in REQUIRED if c not in line) + '"'
    lines.insert(next(i for i,s in enumerate(lines) if s.startswith("validNameChars")),
                 'map "$Papier_font" ' + mappings['map "$Papier_font"'])
    terminal = b"".join(tag(k, struct.pack("<H", FONT_ID) + definitions[k, 6][2:]) for k in (75, 88))
    return {LIB: updated, CONFIG: "\r\n".join(lines).encode("utf-8")}, terminal
