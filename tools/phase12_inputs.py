"""Read only the three base-game tables from each archive, without extracting files."""
import hashlib
import struct
import subprocess
import zlib

from tools.tables import entries, KINDS, TOKEN


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_exact(stream, length):
    data = stream.read(length)
    if len(data) != length:
        raise ValueError("truncated BA2")
    return data


def ba2_directory(stream):
    """GNRL versions 1 and 8 have a 24-byte header and 36-byte file entries."""
    magic, version, kind, count, names = struct.unpack("<4sI4sIQ", read_exact(stream, 24))
    if (magic, kind) != (b"BTDX", b"GNRL") or version not in (1, 8):
        raise ValueError("expected a Fallout 4 GNRL BA2 (version 1 or 8)")
    stream.seek(0, 2)
    end = stream.tell()
    if not 24 + count * 36 <= names <= end or count * 2 > end - names:
        raise ValueError("invalid BA2 directory bounds")
    stream.seek(24)
    directory = read_exact(stream, count * 36)
    stream.seek(names)
    for _, _, _, _, offset, packed, size, _ in struct.iter_unpack("<I4sIIQIII", directory):
        name = read_exact(stream, int.from_bytes(read_exact(stream, 2), "little"))
        if offset < 24 + count * 36 or offset + (packed or size) > names:
            raise ValueError("invalid BA2 member bounds")
        yield name.replace(b"\\", b"/").lower(), offset, packed, size


def base_tables(interface, archive, tar):
    names = {("strings/fallout4_en" + kind).encode(): kind for kind in KINDS}
    originals = {}
    with interface.open("rb") as stream:
        members = [row for row in ba2_directory(stream) if row[0] in names]
        for name, offset, packed, size in members:
            kind = names[name]
            if kind in originals:
                raise ValueError(f"duplicate English member {name!r}")
            stream.seek(offset)
            raw = read_exact(stream, packed or size)
            data = zlib.decompress(raw) if packed else raw
            if len(data) != size:
                raise ValueError("BA2 decompressed size mismatch")
            originals[kind] = data
    if originals.keys() != KINDS:
        raise ValueError("missing base-game English tables")
    translated = {}
    for name, kind in sorted(names.items()):
        translated[kind] = subprocess.check_output([tar, "-xOf", str(archive.resolve()), name.decode()])
    return originals, translated


def parse_tables(raw):
    return {kind: dict(entries(data, kind)) for kind, data in raw.items()}


def coverage(originals, translated):
    rows = []
    for kind in sorted(KINDS):
        en, ua = originals[kind], translated[kind]
        both = en.keys() & ua.keys()
        changed = sum(en[key] != ua[key] for key in both)
        blank = token_changes = invalid = replacements = 0
        for key in both:
            try:
                source, target = en[key].decode(), ua[key].decode()
            except UnicodeDecodeError:
                invalid += 1
                continue
            replacements += "\ufffd" in target
            blank += bool(source.strip()) and not target.strip()
            token_changes += TOKEN.findall(source) != TOKEN.findall(target)
        rows.append(dict(kind=kind[1:], english=len(en), f4ua=len(ua), shared=len(both),
                         missing=len(en) - len(both), extra=len(ua) - len(both),
                         changed=changed, identical=len(both) - changed, newly_blank=blank,
                         invalid_utf8_pairs=invalid, replacement_targets=replacements,
                         token_differences=token_changes))
    return rows


def id_gaps(originals, translated):
    rows = []
    for kind in sorted(KINDS):
        en, ua = originals[kind], translated[kind]
        for key in sorted(en.keys() ^ ua.keys()):
            rows.append(dict(owner="Fallout4.esm", table=kind[1:], string_id=f"{key:08X}",
                             present_in="English" if key in en else "F4UA"))
    return rows
