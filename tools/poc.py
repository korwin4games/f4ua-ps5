"""Replace one ASCII marker in a locally authored Creation Kit ESP."""
import argparse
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


def build(template):
    header, metadata, pos = record(template, 0, b"TES4")
    flags, = struct.unpack_from("<I", header)
    masters = [value for tag, value in fields(metadata) if tag == b"MAST"]
    if flags & (0x01 | 0x80 | 0x200) or masters != [b"Fallout4.esm\0"]:
        raise ValueError("expected a regular inline ESP with only Fallout4.esm as master")
    group, children, end = record(template, pos, b"GRUP", group=True)
    if end != len(template) or group[:8] != b"MISC\0\0\0\0":
        raise ValueError("expected only the top-level MISC group")
    detail, payload, end = record(children, 0, b"MISC")
    flags, form_id = struct.unpack_from("<II", detail)
    if end != len(children) or form_id != TARGET or flags & 0x20:
        raise ValueError("expected one live BobbyPin override")
    compressed = flags & 0x40000
    if compressed:
        if len(payload) < 4:
            raise ValueError("truncated compressed record")
        expected_size, = struct.unpack_from("<I", payload)
        payload = zlib.decompress(payload[4:])
        if len(payload) != expected_size:
            raise ValueError("compressed record size mismatch")
    parts = list(fields(payload))
    if [v for t, v in parts if t == b"EDID"] != [b"BobbyPin\0"]:
        raise ValueError("unexpected editor ID")
    if [v for t, v in parts if t == b"FULL"] != [MARKER]:
        raise ValueError("set the single FULL field to F4UA_PROBE")
    result = bytearray()
    for tag, value in parts:
        if tag == b"FULL":
            value = LABEL.encode("utf-8") + b"\0"
        result.extend(struct.pack("<4sH", tag, len(value)) + value)
    if compressed:
        result = struct.pack("<I", len(result)) + zlib.compress(result)
    item = HEADER.pack(b"MISC", len(result), detail) + result
    return template[:pos] + HEADER.pack(b"GRUP", HEADER.size + len(item), group) + item


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    args = parser.parse_args()
    if args.template.resolve() == OUTPUT.resolve():
        parser.error("use a separate CK template")
    plugin = build(args.template.read_bytes())
    OUTPUT.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as out:
        temporary = Path(out.name)
        out.write(plugin)
    try:
        temporary.replace(OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)
    print(OUTPUT)
