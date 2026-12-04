"""Inventory the supplied 7z in memory with libarchive's bsdtar (Windows tar.exe)."""
import argparse
import codecs
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import tarfile

from tables import entries, KINDS

REPORT = Path(__file__).resolve().parents[1] / "reports" / "inventory.csv"


def inspect(path, data):
    suffix = path.suffix.lower()
    details = {}
    if suffix in KINDS:
        count = invalid = replacement = 0
        for _, raw in entries(data, suffix):
            count += 1
            try:
                replacement += "\ufffd" in raw.decode("utf-8")
            except UnicodeDecodeError:
                invalid += 1
        details.update(entries=count, invalid_utf8=invalid, replacement_chars_entries=replacement)
    elif suffix == ".txt":
        enc = "utf-8-sig" if data.startswith(codecs.BOM_UTF8) else "utf-8"
        if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            enc = "utf-16"
        try:
            data.decode(enc)
        except UnicodeDecodeError:
            enc = "undetermined"
        details["encoding_or_signature"] = enc
    elif suffix == ".swf":
        details["encoding_or_signature"] = data[:3].decode("ascii")
    return details


def inventory(archive, tar):
    # No archive member becomes a filesystem path.
    snapshot = subprocess.check_output([tar, "-cf", "-", "@" + str(archive.resolve())])
    rows = []
    with tarfile.open(fileobj=io.BytesIO(snapshot)) as members:
        for member in members:
            path = Path(member.name)
            row = {"path": member.name, "format": "directory", "bytes": member.size}
            if member.isfile():
                data = members.extractfile(member).read()
                row.update(format=path.suffix.lower()[1:], sha256=hashlib.sha256(data).hexdigest())
                row.update(inspect(path, data))
            elif not member.isdir():
                raise ValueError(f"unexpected archive member type: {member.name}")
            rows.append(row)
    return sorted(rows, key=lambda row: row["path"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--tar", default="tar", help="bsdtar executable with 7z support")
    args = parser.parse_args()
    rows = inventory(args.archive, args.tar)
    fields = ["path", "format", "bytes", "sha256", "entries", "invalid_utf8",
              "replacement_chars_entries", "encoding_or_signature"]
    with REPORT.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} members. Source SHA-256 {hashlib.sha256(args.archive.read_bytes()).hexdigest()}")
