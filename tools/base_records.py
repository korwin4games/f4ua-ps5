"""Fallout4.esm localized field schema and bounded record reader for the base-game port."""
import struct
import zlib

from tools.poc import HEADER

# xEdit f5c00f3, Core/wbDefinitionsFO4.pas and wbLocalization.pas.
FULL = set(b"AACT ACTI ALCH AMMO ARMO AVIF BOOK CELL CLAS CLFM CMPO CONT DIAL DOOR ENCH EXPL EYES FACT "
           b"FLOR FLST FURN HAZD HDPT INGR KEYM KYWD LCTN LIGH MESG MGEF MISC MSTT NOTE NPC_ OMOD "
           b"PERK PROJ QUST RACE REFR SCOL SNCT SPEL STAT TACT TERM TREE WATR WEAP WRLD".split())
DESC = set(b"ALCH AMMO ARMO AVIF BOOK CLAS COBJ COLL LSCR MESG OMOD PERK RACE SPEL WEAP".split())
SPECIAL = {b"ACTI": b"ATTX", b"ALCH": b"DNAM", b"AMMO": b"ONAM", b"AVIF": b"ANAM",
           b"BOOK": b"CNAM", b"BPTD": b"BPTN", b"DOOR": b"ONAM CNAM", b"FACT": b"MNAM FNAM",
           b"FLOR": b"ATTX RNAM", b"FURN": b"ATTX", b"INFO": b"NAM1 RNAM", b"INNR": b"WNAM",
           b"LVLI": b"ONAM", b"MESG": b"ITXT NNAM", b"MGEF": b"DNAM", b"NPC_": b"SHRT",
           b"PERK": b"EPF2", b"QUST": b"CNAM", b"RACE": b"TTGP MPPN FMRN", b"REGN": b"RDMP",
           b"TERM": b"NAM0 WNAM BTXT ITXT RNAM UNAM"}
SCHEMA = {sig: set(SPECIAL.get(sig, b"").split()) for sig in FULL | DESC | SPECIAL.keys() | {b"GMST"}}
for sig in FULL:
    SCHEMA[sig].add(b"FULL")
for sig in DESC:
    SCHEMA[sig].add(b"DESC")


def records(data, start, end, path=()):
    while start < end:
        body = start + HEADER.size
        if body > end:
            raise ValueError("truncated record header")
        sig, size, detail = HEADER.unpack_from(data, start)
        stop = start + size if sig == b"GRUP" else body + size
        if not body <= stop <= end:
            raise ValueError(f"invalid bounds for {sig!r} at {start}")
        if sig == b"GRUP":
            yield from records(data, body, stop, path + (detail,))
        else:
            yield path, sig, detail, body, stop
        start = stop


def payload(data, detail, start, stop):
    raw = data[start:stop]
    if int.from_bytes(detail[:4], "little") & 0x40000:
        size, = struct.unpack_from("<I", raw)
        raw = zlib.decompress(raw[4:])
        if len(raw) != size:
            raise ValueError("decompressed record size mismatch")
    return raw


def fields(data):
    """Yield complete wire span and value offsets, including XXXX extended sizes."""
    start = 0
    while start < len(data):
        tag, size = struct.unpack_from("<4sH", data, start)
        value = start + 6
        if tag == b"XXXX":
            if size != 4:
                raise ValueError("invalid XXXX length")
            size, tag, _ = struct.unpack_from("<I4sH", data, value)
            value += 10
        stop = value + size
        if stop > len(data):
            raise ValueError(f"truncated {tag!r}")
        yield tag, start, value, stop
        start = stop


def localized(sig, data):
    """Return exact (field tag, raw start, value start, stop, table kind, ID) locations."""
    tags = SCHEMA[sig]
    is_string_setting = False
    objective = False
    perk_type = None
    result = []
    for tag, start, value, stop in fields(data):
        if sig == b"GMST" and tag == b"EDID":
            is_string_setting = data[value:value + 1] == b"s"
        elif sig == b"QUST":
            if tag == b"QOBJ":
                objective = True
            elif tag == b"ANAM":
                objective = False  # start of aliases; final NNAM is a plain developer string.
        elif sig == b"PERK":
            if tag == b"EPFT":
                perk_type = data[value]
            elif tag in (b"PRKE", b"PRKF"):
                perk_type = None
        if tag not in tags and not (
            (sig == b"GMST" and tag == b"DATA" and is_string_setting)
            or (sig == b"QUST" and tag == b"NNAM" and objective)
            or (sig == b"PERK" and tag == b"EPFD" and perk_type == 7)
        ):
            continue
        if stop - value != 4:
            raise ValueError(f"unexpected localized field size {sig!r}.{tag!r}: {stop-value}")
        kind = ".strings"
        if (tag == b"DESC" and sig != b"LSCR") or (tag == b"CNAM" and sig in (b"BOOK", b"QUST")):
            kind = ".dlstrings"
        elif sig == b"INFO" and tag == b"NAM1":
            kind = ".ilstrings"
        key, = struct.unpack_from("<I", data, value)
        result.append((tag, start, value, stop, kind, key))
    return result


def editor_texts(master, english, merged):
    """Apply reviewed CK text corrections only where every field using that ID agrees."""
    proposed = {}
    for kind, values in merged.items():
        for key, target in values.items():
            source = english[kind][key]
            if source == target:
                continue
            if kind == ".strings" and target.endswith(b" ") and not source.endswith(b" "):
                trimmed = target.rstrip(b" ")
                if trimmed:
                    proposed[(kind, key)] = ("display-name", trimmed)
            elif kind == ".dlstrings":
                clean = target.replace("–".encode(), b"-").replace("\u200b".encode(), b"")
                if clean != target:
                    proposed[(kind, key)] = ("book-text", clean)

    uses = {}
    for _, sig, detail, start, stop in records(master, 0, len(master)):
        if sig not in SCHEMA:
            continue
        raw = payload(master, detail, start, stop)
        if sig == b"REFR" and b"FULL" not in raw:
            continue
        for tag, _, _, _, kind, key in localized(sig, raw):
            item = (kind, key)
            if item not in proposed:
                continue
            rule, _ = proposed[item]
            if rule == "display-name":
                applies = (tag == b"FULL" and sig != b"CELL") or (sig, tag) == (b"NPC_", b"SHRT")
            else:
                applies = (sig, tag) == (b"BOOK", b"DESC")
            if uses.setdefault(item, applies) != applies:
                raise ValueError(f"conflicting uses for CK text correction {kind} {key:08X}")

    texts = {kind: values.copy() for kind, values in merged.items()}
    changes = {}
    for (kind, key), applies in uses.items():
        if applies:
            rule, corrected = proposed[(kind, key)]
            texts[kind][key] = corrected
            changes[(kind, key)] = rule
    return texts, changes


def inline_fields(raw, slots, texts):
    chunks = []
    pos = 0
    for tag, start, _, stop, kind, key in slots:
        value = (texts[kind][key] if key else b"") + b"\0"
        chunks.append(raw[pos:start])
        if len(value) > 0xFFFF:
            chunks.append(struct.pack("<4sHI4sH", b"XXXX", 4, len(value), tag, 0))
        else:
            chunks.append(struct.pack("<4sH", tag, len(value)))
        chunks.append(value)
        pos = stop
    return b"".join(chunks) + raw[pos:]
