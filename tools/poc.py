"""Replace one ASCII marker in a locally authored Creation Kit ESP."""
import argparse
import hashlib
import mmap
from pathlib import Path
import struct
import tempfile
import zlib

HEADER = struct.Struct("<4sI16s")
TARGET = 0x0000000A
MARKER = b"F4UA_PROBE\0"
LABEL = "Шпилька Ґґ Єє Іі Її п’ять"
OUTPUT = Path(__file__).resolve().parents[1] / "build" / "F4UAProbe.esp"


def record(data, offset, expected, group=False):
    if offset + HEADER.size > len(data):
        raise ValueError("truncated record header")
    tag, size, detail = HEADER.unpack_from(data, offset)
    end = offset + size if group else offset + HEADER.size + size
    start = offset + HEADER.size
    if tag != expected or not start <= end <= len(data):
        raise ValueError(f"expected a complete {expected!r} record")
    return detail, data[start:end], end


def fields(payload):
    pos = 0
    while pos < len(payload):
        if pos + 6 > len(payload):
            raise ValueError("truncated subrecord header")
        tag, length = struct.unpack_from("<4sH", payload, pos)
        end = pos + 6 + length
        if tag == b"XXXX" or end > len(payload):
            raise ValueError("unsupported extended or truncated subrecord")
        yield tag, payload[pos + 6:end]
        pos = end


def probe_record(template):
    header, metadata, pos = record(template, 0, b"TES4")
    flags, = struct.unpack_from("<I", header)
    masters = [value for tag, value in fields(metadata) if tag == b"MAST"]
    if flags & (0x01 | 0x80 | 0x200) or masters != [b"Fallout4.esm\0"]:
        raise ValueError("expected a regular inline ESP with only Fallout4.esm as master")
    return (pos, *item_record(template, pos))


def item_record(template, pos):
    group, children, end = record(template, pos, b"GRUP", group=True)
    if end != len(template) or group[:8] != b"MISC\0\0\0\0":
        raise ValueError("expected only the top-level MISC group")
    detail, payload, end = record(children, 0, b"MISC")
    flags, form_id = struct.unpack_from("<II", detail)
    if end != len(children) or form_id != TARGET or flags & 0x20:
        raise ValueError("expected one live BobbyPin override")
    return group, detail, decoded_fields(flags, payload)


def decoded_fields(flags, payload):
    compressed = flags & 0x40000
    if compressed:
        if len(payload) < 4:
            raise ValueError("truncated compressed record")
        expected_size, = struct.unpack_from("<I", payload)
        payload = zlib.decompress(payload[4:])
        if len(payload) != expected_size:
            raise ValueError("compressed record size mismatch")
    return list(fields(payload))


def check_identity(parts):
    if [v for t, v in parts if t == b"EDID"] != [b"BobbyPin\0"]:
        raise ValueError("unexpected editor ID")


def pack_field(tag, value):
    return struct.pack("<4sH", tag, len(value)) + value


def write_probe(prefix, group, detail, parts, name):
    payload = b"".join(pack_field(tag, name if tag == b"FULL" else value) for tag, value in parts)
    if int.from_bytes(detail[:4], "little") & 0x40000:
        payload = struct.pack("<I", len(payload)) + zlib.compress(payload)
    item = HEADER.pack(b"MISC", len(payload), detail) + payload
    return prefix + HEADER.pack(b"GRUP", HEADER.size + len(item), group) + item


def restore_ck_stub(template, original):
    """Expand the observed masterless CK BobbyPin stub using the installed base record."""
    header, metadata, pos = record(template, 0, b"TES4")
    contents = list(fields(metadata))
    if any(tag == b"MAST" for tag, _ in contents):
        return template
    if header[:8] != bytes(8) or [tag for tag, _ in contents] != [b"HEDR", b"CNAM", b"INTV"]:
        raise ValueError("unrecognized masterless CK header")
    if contents[0][1] != struct.pack("<fII", 1.0, 2, 0x800) or len(contents[2][1]) != 4:
        raise ValueError("unexpected header data in masterless CK template")
    group, detail, parts = item_record(template, pos)
    if detail[:4] != bytes(4) or parts != [(b"EDID", b"BobbyPin\0"), (b"OBND", bytes(12)),
                                            (b"FULL", MARKER), (b"DATA", bytes(8))]:
        raise ValueError("masterless template must be the single unmodified CK BobbyPin stub and marker")
    master_detail, master_parts = original
    # FULL is the sole localized subrecord in this observed schema.
    if [t for t, _ in master_parts] != b"EDID OBND PTRN FULL MODL MODT YNAM KSIZ KWDA DATA".split():
        raise ValueError("unsupported installed BobbyPin schema for stub recovery")
    # Keep the CK file header and group; insert the base dependency before INTV.
    contents[2:2] = [(b"MAST", b"Fallout4.esm\0"), (b"DATA", bytes(8))]
    metadata = b"".join(pack_field(tag, value) for tag, value in contents)
    prefix = HEADER.pack(b"TES4", len(metadata), header) + metadata
    return write_probe(prefix, group, master_detail, master_parts, MARKER)


def build(template, original=None):
    if original is not None:
        template = restore_ck_stub(template, original)
        verify_against_master(template, original, MARKER)
    pos, group, detail, parts = probe_record(template)
    check_identity(parts)
    if [v for t, v in parts if t == b"FULL"] != [MARKER]:
        raise ValueError("set the single FULL field to F4UA_PROBE")
    name = LABEL.encode("utf-8") + b"\0"
    plugin = write_probe(template[:pos], group, detail, parts, name)
    if original is not None:
        verify_against_master(plugin, original, name)
    return plugin


def members(data, start, end, *, groups=False):
    """Iterate bounded master headers without copying the contents of skipped records."""
    while start < end:
        payload = start + HEADER.size
        if payload > end:
            raise ValueError("truncated master header")
        tag, size, detail = HEADER.unpack_from(data, start)
        stop = start + size if groups else payload + size
        if not payload <= stop <= end:
            raise ValueError("master record or group exceeds its container")
        yield tag, detail, payload, stop
        start = stop


def master_record(path):
    """Read the master-relative BobbyPin MISC from the installed base game."""
    if path.name.lower() != "fallout4.esm":
        raise ValueError("expected the installed Fallout4.esm")
    with path.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
        header, metadata, pos = record(data, 0, b"TES4")
        if (int.from_bytes(header[:4], "little") & 0x81) != 0x81:
            raise ValueError("expected a localized ESM")
        if any(tag == b"MAST" for tag, _ in fields(metadata)):
            raise ValueError("expected the base game master with no parent masters")
        found = None
        for tag, group, start, end in members(data, pos, len(data), groups=True):
            if tag != b"GRUP":
                raise ValueError("invalid top-level master group")
            if group[:8] != b"MISC\0\0\0\0":
                continue
            for sig, detail, offset, stop in members(data, start, end):
                if sig != b"MISC":
                    raise ValueError("invalid record in master MISC group")
                flags, form = struct.unpack_from("<II", detail)
                if form != TARGET:
                    continue
                if found is not None or flags & 0x20:
                    raise ValueError("duplicate or deleted master BobbyPin")
                parts = decoded_fields(flags, data[offset:stop])
                check_identity(parts)
                names = [v for t, v in parts if t == b"FULL"]
                if len(names) != 1 or len(names[0]) != 4:
                    raise ValueError("expected one localized FULL string ID in the master")
                found = detail, parts
    if found is None:
        raise ValueError("master BobbyPin is missing")
    return found


def verify_against_master(plugin, original, expected):
    _, _, detail, parts = probe_record(plugin)
    check_identity(parts)
    original_detail, original_parts = original
    flag_delta = int.from_bytes(detail[:4], "little") ^ int.from_bytes(original_detail[:4], "little")
    # Bytes 8..11 contain edit tracking. Preserve all flags except storage compression.
    if flag_delta & ~0x40000 or detail[4:8] != original_detail[4:8] or detail[12:] != original_detail[12:]:
        raise ValueError("record flags, FormID or record version metadata differ from master")
    if [t for t, _ in parts] != [t for t, _ in original_parts]:
        raise ValueError("subrecord count, order or type differs from master")
    for (tag, actual), (_, source) in zip(parts, original_parts):
        if actual != (expected if tag == b"FULL" else source):
            raise ValueError(f"unexpected {tag.decode('ascii')} payload")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("template", type=Path, nargs="?", help="CK-authored marker ESP to build")
    inputs.add_argument("--check-candidate", type=Path, help="reopen a built ESP and compare it to the master")
    parser.add_argument("--master", type=Path, help="installed Fallout4.esm, read only")
    args = parser.parse_args()
    if args.check_candidate and not args.master:
        parser.error("--check-candidate requires --master")
    if not args.template and not args.master:
        parser.error("supply a template or --master")
    original = master_record(args.master) if args.master else None
    if original:
        parts = original[1]
        string_id = next(int.from_bytes(value, "little") for tag, value in parts if tag == b"FULL")
        print(f"Fallout4.esm MISC {TARGET:08X} BobbyPin: {len(parts)} subrecords, FULL ID {string_id:08X}")
    label = LABEL.encode("utf-8") + b"\0"
    if args.check_candidate:
        candidate = args.check_candidate.read_bytes()
        verify_against_master(candidate, original, label)
        print(f"Verified candidate SHA-256 {hashlib.sha256(candidate).hexdigest()}")
    if not args.template:
        raise SystemExit(0)
    if args.template.resolve() == OUTPUT.resolve():
        parser.error("use a separate CK template")
    template = args.template.read_bytes()
    plugin = build(template, original)
    OUTPUT.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as out:
        temporary = Path(out.name)
        out.write(plugin)
    try:
        temporary.replace(OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Template SHA-256 {hashlib.sha256(template).hexdigest()}")
    print(OUTPUT)
