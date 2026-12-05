"""Read Fallout string tables without exporting translations."""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import sys

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

KINDS = {".strings", ".ilstrings", ".dlstrings"}


def entries(data, kind):
    if kind not in KINDS or len(data) < 8:
        raise ValueError("invalid table type or header")
    count, size = struct.unpack_from("<II", data)
    start = 8 + 8 * count
    if start + size != len(data):
        raise ValueError("directory or payload size mismatch")
    seen = set()
    for key, offset in struct.iter_unpack("<II", data[8:start]):
        if key in seen or offset >= size:
            raise ValueError(f"duplicate ID or invalid offset at {key:#x}")
        seen.add(key)
        pos = start + offset
        if kind == ".strings":
            end = data.find(b"\0", pos)
            if end < 0:
                raise ValueError(f"missing terminator at {key:#x}")
        else:
            if pos + 4 > len(data):
                raise ValueError(f"truncated length at {key:#x}")
            length, = struct.unpack_from("<I", data, pos)
            pos += 4
            end = pos + length - 1
            if not length or end >= len(data) or data[end] or b"\0" in data[pos:end]:
                raise ValueError(f"invalid length-prefixed string at {key:#x}")
        yield key, data[pos:end]


# Historical audit signature. Keep this stable for comparisons to the Phase 5.1 report.
TOKEN = re.compile(r"</?[^<>\n]+>|%%|%(?:\d+\$)?[-+ #0]*\d*(?:\.\d+)?[diufsgxX]|\{[^{}\n]+\}")


def compare(source, translated, *, kind=None, display_overrides=None):
    from tools.table_syntax import check_field
    from tools.phase511_contracts import DISPLAY_CONTRACTS
    if source.keys() != translated.keys():
        raise ValueError("string ID sets differ")
    failures = []
    for key, text in source.items():
        try:
            pair = kind, key
            contract = (display_overrides or {}).get(pair, DISPLAY_CONTRACTS.get(pair))
            check_field(text, translated[key], contract, pair=pair)
        except ValueError as exc:
            failures.append(f"{key:08X}: {exc}")
    if failures:
        raise ValueError("\n".join(failures))


def read_texts(path, *, stock=False):
    from tools.phase12 import ENGLISH_SHA
    raw = path.read_bytes()
    kind = path.suffix.lower()
    legacy = stock and hashlib.sha256(raw).hexdigest() == ENGLISH_SHA.get(kind)
    result = {}
    for key, value in entries(raw, kind):
        try:
            result[key] = value.decode("utf-8")
        except UnicodeDecodeError:
            if not legacy:
                raise ValueError(f"invalid UTF-8 at {kind} {key:08X}") from None
            result[key] = value.decode("cp1252")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare corresponding tables from the same game build.")
    parser.add_argument("source", type=Path)
    parser.add_argument("translation", type=Path)
    args = parser.parse_args()
    if args.source.suffix.lower() != args.translation.suffix.lower():
        parser.error("table kinds differ")
    from tools import phase53_book_styles
    source = read_texts(args.source, stock=True)
    paper = hashlib.sha256(args.translation.read_bytes()).hexdigest() == phase53_book_styles.TABLE_SHA
    compare(source, read_texts(args.translation), kind=args.source.suffix.lower(),
            display_overrides=phase53_book_styles.contracts(source) if paper else None)
    print("IDs, UTF-8 and recognized tokens verified.")
