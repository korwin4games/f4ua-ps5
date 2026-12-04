"""Read Fallout string tables without exporting translations."""
import argparse
from pathlib import Path
import re
import struct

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


# Conservative sequence check for common UI markup and substitution tokens.
TOKEN = re.compile(r"</?[^<>\n]+>|%%|%(?:\d+\$)?[-+ #0]*\d*(?:\.\d+)?[diufsgxX]|\{[^{}\n]+\}")


def compare(source, translated):
    if source.keys() != translated.keys():
        raise ValueError("string ID sets differ")
    for key, text in source.items():
        target = translated[key]
        if text.strip() and not target.strip():
            raise ValueError(f"empty translation at {key:#x}")
        if "\ufffd" in target or "\0" in target:
            raise ValueError(f"damaged translation at {key:#x}")
        if TOKEN.findall(text) != TOKEN.findall(target):
            raise ValueError(f"changed token sequence at {key:#x}")


def read_texts(path):
    return {key: raw.decode("utf-8") for key, raw in entries(path.read_bytes(), path.suffix.lower())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare corresponding tables from the same game build.")
    parser.add_argument("source", type=Path)
    parser.add_argument("translation", type=Path)
    args = parser.parse_args()
    if args.source.suffix.lower() != args.translation.suffix.lower():
        parser.error("table kinds differ")
    compare(read_texts(args.source), read_texts(args.translation))
    print("IDs, UTF-8 and recognized tokens verified.")
