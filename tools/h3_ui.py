"""Restore the four PS4 display captions and punctuate the V.A.T.S. control row."""
import codecs

from tools import phase52_ui, phase53_fonts, phase542_fonts
from tools.base_assets import PRINTF, UI, ui_lines
from tools.base_menus import MAIN
from tools.h3_text import normalize
from tools.phase12_inputs import sha
from tools.phase542_subtitles import HUD
from tools.ui_abc import MovieABC
from tools.ui_font_audit import faces
from tools.ui_swf import transform

LOAD = b"interface/loadingmenu.swf"
# reports/phase52-ui-coverage.csv, ABC 0. The earlier renderer has already
# substituted dictionary values at these indices. Key off the site, never
# replace a label throughout the movie or rewrite an input identifier.
SITES = {
    HUD: {1138: "$TAKE", 1142: "$QuickContainerTransfer"},
    LOAD: {319: "$VDSGPrepend", 327: "$LEVEL"},
}
CAPTIONS = {
    "$TAKE": "ВЗЯТИ", "$QuickContainerTransfer": "ПЕРЕДАТИ",
    "$VDSGPrepend": "Каталог VDSG №", "$LEVEL": "РІВЕНЬ", "$VATS": "V.A.T.S.",
}
CONTROL_ROW = 659
STOCK_ROW_SHA = "e10d55a68982b7aca50b5ec8c7eb8848310a7d9a682399f03cb3f5da70b888a0"


def _dictionary(blob, glyphs):
    lines, before = ui_lines(blob)
    if not CAPTIONS.keys() <= before.keys():
        raise ValueError("Required H3 caption missing from the interface dictionary")
    after = {key: normalize(value) for key, value in before.items()}
    for key, label in CAPTIONS.items():
        old = before[key]
        if key == "$VDSGPrepend" and False in glyphs.values():
            label = "Каталог VDSG, номер"
        # Both loading-screen numbers are live values appended by the movie.
        # Keep the source padding and separate the catalogue sign from the ID.
        suffix = old[len(old.rstrip()):] or (" " if key == "$VDSGPrepend" else "")
        after[key] = old[:len(old) - len(old.lstrip())] + label + suffix
    for key, old in before.items():
        if PRINTF.findall(old.encode()) != PRINTF.findall(after[key].encode()):
            raise ValueError(f"Changed display placeholder in {key}")
    rendered = [key + "\t" + after[key] if key else ""
                for key in (line.partition("\t")[0] for line in lines)]
    result = codecs.BOM_UTF16_LE + "\r\n".join(rendered).encode("utf-16le")
    if ui_lines(result)[1] != after:
        raise ValueError("H3 dictionary readback mismatch")
    return result, before, after


def _control(abc, previous):
    # Phase 5.2 inserted a display lookup just before the original return.
    # Check that original method, then handle both raw and already-rendered
    # captions at the same boundary. Keep the old input and comparison keys.
    bodies = [code for i, _, _, _, code, _ in abc.bodies() if i == CONTROL_ROW]
    field = phase52_ui.field_code(abc, "textField")
    if len(bodies) != 1 or not bodies[0].endswith(b"\x47"):
        raise ValueError("Missing or ambiguous VATS control row")
    code = bodies[0]
    if not any(code.startswith(field + b"\x12", i) and sha(code[:i] + b"\x47") == STOCK_ROW_SHA
               for i in range(len(code))):
        raise ValueError("Unrecognized VATS control renderer")
    target = CAPTIONS["$VATS"]
    aliases = {"VATS", "VATS.", "V.A.T.S", "$VATS", previous} - {target}
    phase52_ui.row(abc, dict.fromkeys(aliases, target), CONTROL_ROW, sha(code), "textField")


def _movie(path, movie, before, after):
    seen = False

    def edit(kind, body, parent):
        nonlocal seen
        if kind != 82:
            return body
        if seen or parent is not None:
            raise ValueError(f"Ambiguous ABC in {path!r}")
        seen = True
        pos = body.index(0, 4) + 1
        abc = MovieABC(body[pos:])
        if path == MAIN:
            _control(abc, before["$VATS"])
        else:
            for index, key in SITES[path].items():
                if index >= len(abc.strings) or abc.strings[index] != before[key]:
                    raise ValueError(f"Unexpected {path!r} caption at {index} ({key})")
                abc.strings[index] = after[key]
        updated = abc.data()
        if MovieABC(updated).strings != abc.strings:
            raise ValueError(f"Caption readback failed in {path!r}")
        return body[:pos] + updated

    result = transform(movie, edit)
    if not seen:
        raise ValueError(f"No ABC in {path!r}")
    return result


def patch_ui(members):
    """Apply to an authenticated H2 overlay with the rc3 HUD and Unified loading movie."""
    if not {UI, MAIN, *SITES} <= members.keys():
        raise ValueError("Incomplete H3 interface")
    glyphs = {}
    for lib in (phase542_fonts.LIB, phase53_fonts.LIB):
        if lib in members:
            for name, bold, outlines in faces(members[lib]):
                if name == "Roboto Condensed":
                    glyphs["bold" if bold else "regular"] = "№" in outlines and len(outlines["№"][0]) > 2
    dictionary, before, after = _dictionary(members[UI], glyphs)
    updates = {UI: dictionary}
    for path in (*SITES, MAIN):
        updates[path] = _movie(path, members[path], before, after)
    members.update(updates)
    return {"caption_slots": {path.decode(): sorted(sites) for path, sites in SITES.items()},
            "control_row": CONTROL_ROW, "numero_glyph": glyphs,
            "changed_keys": sorted(key for key in before if before[key] != after[key])}
