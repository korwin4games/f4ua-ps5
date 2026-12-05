"""Enable or remove early loading of the localization in a Fallout 4 player profile."""
import argparse
import codecs
import ctypes
import os
from pathlib import Path
import re
import tempfile

from tools.base_port import ARCHIVE
from tools.phase12 import write_atomic


KEY = "sResourceStartUpArchiveList"
SECTION = re.compile(r"^[ \t]*\[([^\]]+)\][ \t]*(?:[;#].*)?$", re.I)
SETTING = re.compile(r"^([ \t]*" + KEY + r"[ \t]*=[ \t]*)([^;#\r\n]*?)([ \t]*(?:[;#].*)?)$", re.I)


def documents_profile():
    if os.name != "nt":
        raise ValueError("specify the game profile with --profile")
    folder = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, folder):
        raise OSError("could not locate the Windows Documents folder")
    return Path(folder.value) / "My Games/Fallout4"


def decode(blob):
    for mark, encoding in ((codecs.BOM_UTF8, "utf-8"), (codecs.BOM_UTF16_LE, "utf-16le"),
                           (codecs.BOM_UTF16_BE, "utf-16be")):
        if blob.startswith(mark):
            return mark, encoding, blob[len(mark):].decode(encoding)
    # The names we edit are ASCII. Preserve every unrelated byte in BOM-less profiles.
    return b"", "latin1", blob.decode("latin1")


def locate(lines):
    section = end = entry = None
    inside = False
    for index, line in enumerate(lines):
        body = line.rstrip("\r\n")
        heading = SECTION.fullmatch(body)
        if heading:
            if inside:
                end = index
            inside = heading[1].strip().casefold() == "archive"
            if inside:
                if section is not None:
                    raise ValueError("multiple [Archive] sections in the profile")
                section = index
        elif inside and SETTING.fullmatch(body):
            if entry is not None:
                raise ValueError(f"multiple {KEY} values in [Archive]")
            entry = index
    return section, end if end is not None else len(lines), entry


def edit(custom, base, *, remove=False):
    mark, encoding, text = decode(custom)
    lines = text.splitlines(keepends=True)
    section, end, entry = locate(lines)
    base_lines = decode(base)[2].splitlines()
    base_entry = locate(base_lines)[2]
    inherited = SETTING.fullmatch(base_lines[base_entry])[2] if base_entry is not None else None
    match = SETTING.fullmatch(lines[entry].rstrip("\r\n")) if entry is not None else None
    value = match[2] if match else inherited
    if value is None:
        if remove:
            return custom
        raise ValueError(f"no inherited {KEY} in the initialized Fallout4.ini")
    parts = value.split(",")
    remaining = [p for p in parts if p.strip().casefold() != ARCHIVE.casefold()]
    present = len(remaining) != len(parts)
    if (remove and not present) or (not remove and present):
        return custom
    newline = "\r\n" if "\r\n" in text or "\n" not in text else "\n"
    if remove:
        if entry is None:
            raise ValueError(f"{ARCHIVE} is inherited from Fallout4.ini; review that profile setting")
        updated = ",".join(remaining).strip()
        if updated == inherited and not match[3].strip():
            del lines[entry]
        else:
            lines[entry] = lines[entry].replace(match[0], match[1] + updated + match[3], 1)
    elif match:
        lines[entry] = lines[entry].replace(match[0], match[1] + value + (", " if value else "") + ARCHIVE + match[3], 1)
    else:
        if end and not lines[end - 1].endswith(("\r", "\n")):
            lines[end - 1] += newline
        addition = [] if section is not None else ["[Archive]" + newline]
        addition.append(KEY + "=" + value + (", " if value else "") + ARCHIVE + newline)
        lines[end:end] = addition
    return mark + "".join(lines).encode(encoding)


def configure(profile, *, remove=False):
    base = profile / "Fallout4.ini"
    path = profile / "Fallout4Custom.ini"
    if not base.is_file():
        raise ValueError(f"missing initialized game profile: {base}")
    lock = profile / ".f4ua-profile.lock"
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_TEMPORARY", 0))
    try:
        before = path.read_bytes() if path.exists() else b""
        after = edit(before, base.read_bytes(), remove=remove)
        if before != after:
            if path.exists():
                with tempfile.NamedTemporaryFile(dir=profile, prefix="Fallout4Custom-before-F4UA-",
                                                 suffix=".bak", delete=False) as backup:
                    backup.write(before)
                print(f"Profile backup: {backup.name}")
            if (path.read_bytes() if path.exists() else b"") != before:
                raise ValueError("player settings changed during configuration")
            write_atomic(path, after)
            if path.read_bytes() != after:
                raise ValueError("startup archive setting readback failed")
        print(f"Early archive {'removed' if remove else 'configured'}: {path}")
    finally:
        os.close(descriptor)
        if os.name != "nt":
            lock.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()
    configure(args.profile or documents_profile(), remove=args.remove)
