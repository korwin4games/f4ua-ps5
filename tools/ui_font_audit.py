"""Audit actual DefineFont3 outlines, including encoded missing-glyph boxes."""
from pathlib import Path
import re
import struct
import subprocess

from tools.phase12_inputs import sha
from tools.terminal_glyphs import EXTRA, REQUIRED
from tools.ui_swf import movie_data, rect_end, tags


def faces(movie):
    data = movie_data(movie)
    for kind, body, _ in tags(data, rect_end(data, 0) + 4):
        if kind != 75:
            continue
        flags = body[2]
        pos = 5 + body[4]
        name = body[5:pos].rstrip(b"\0").decode()
        n, = struct.unpack_from("<H", body, pos)
        start = pos + 2
        fmt = "I" if flags & 8 else "H"
        offsets = struct.unpack_from(f"<{n+1}{fmt}", body, start)
        code_pos = start + offsets[-1]
        fmt = "H" if flags & 4 else "B"
        codes = struct.unpack_from(f"<{n}{fmt}", body, code_pos)
        layout = code_pos + n * struct.calcsize(fmt)
        advances = struct.unpack_from(f"<{n}h", body, layout+6) if flags & 128 else [None]*n
        shapes = {chr(code): (body[start+offsets[i]:start+offsets[i+1]], advances[i])
                  for i, code in enumerate(codes)}
        yield name, bool(flags & 1), shapes


def coverage(glyphs):
    # The stock terminal uses the same rectangular outline for dozens of
    # unrelated letters. Legitimate Latin/Cyrillic homographs may share a shape.
    boxes = {glyphs[c][0] for c in ("\ufffd", "\u0400", "\u0402") if c in glyphs}
    boxes = {s for s in boxes if sum(v[0] == s for v in glyphs.values()) >= 8}
    return {"absent": "".join(c for c in REQUIRED if c not in glyphs),
            "empty_or_box": "".join(c for c in REQUIRED if c in glyphs and
                                    (len(glyphs[c][0]) <= 2 or glyphs[c][0] in boxes))}


def audit(stock, config, archive, tar):
    if sha(config) != "2c769ae811ab7d4d01386ec66637cc8cb8bd6042a7e4630f694c54f83fd6e674":
        raise ValueError("unreviewed stock font configuration")
    if sha(stock) != "f654912d22e2645c63f3008b34fdd07587c2b7abdba3b02493cac976079b0479":
        raise ValueError("unreviewed stock font library")
    terminal = next(g for name, _, g in faces(stock) if name == "Share-TechMono Regular")
    result = coverage(terminal)
    if set(result["absent"] + result["empty_or_box"]) != set(EXTRA):
        raise ValueError("terminal glyph coverage differs from reviewed stock")
    ua_config = subprocess.check_output([tar, "-xOf", str(Path(archive).resolve()), "Interface/FontConfig.txt"])
    def config_info(blob):
        text = blob.decode("utf-8-sig")
        return {"fontlib": re.findall(r'^fontlib "([^"]+)"', text, re.MULTILINE),
                "terminal_face": re.search(r'^map "\$Terminal_Font" = "([^"]+)"', text, re.MULTILINE)[1]}
    report = {"stock_terminal": result, "f4ua_fonts": {}, "stock_config": config_info(config),
              "f4ua_config": config_info(ua_config)}
    for path in ("fonts_en.swf", "Translations/fonts_en.swf", "fonts_fr.swf",
                 "fonts_console.swf", "CustomFonts.swf"):
        blob = subprocess.check_output([tar, "-xOf", str(Path(archive).resolve()), "Interface/" + path])
        report["f4ua_fonts"][path] = {
            "sha256": sha(blob), "faces": [{"name": n, "bold": b, **coverage(g)} for n,b,g in faces(blob)]}
    return report
