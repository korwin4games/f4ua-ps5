"""Append reviewed English-slot perk tables to a pinned Integrated archive."""
import io
import struct
import zlib

from tools import base_assets, phase4_audit as audit, unified_archive as ua
from tools.tables import entries

OWNERS = {audit.MODULES["coast"], audit.MODULES["nukaworld"]}
KINDS = {".strings", ".dlstrings"}


def _stem_hash(stem):
    # Same filename convention as base_assets.pack's renamed_stems.
    return zlib.crc32(stem, 0xffffffff) ^ 0xffffffff


def append(base: bytes, additions: dict[str, dict[str, bytes]]) -> bytes:
    """Preserve original members in order and append only complete STRINGS/DLSTRINGS pairs."""
    if not additions or not additions.keys() <= OWNERS:
        raise ValueError("unexpected perk table owner")
    rows, members = ua.decode(base)
    headers = dict(base_assets.directory_headers(io.BytesIO(base), enumerate(rows)))
    identities = {header[:12] for header in headers.values()}
    extra = []
    for owner in sorted(additions):
        tables = additions[owner]
        if tables.keys() != KINDS:
            raise ValueError(f"expected STRINGS and DLSTRINGS for {owner}")
        for name, kind in sorted(audit.table_names(owner).items()):
            if kind not in KINDS:
                continue
            if name in members:
                raise ValueError(f"archive path collision: {name!r}")
            data = tables[kind]
            if not isinstance(data, bytes) or not dict(entries(data, kind)):
                raise ValueError(f"expected a nonempty table: {name!r}")

            # The path's folder and extension are identical to the stock Base
            # table's. Keep that platform's exact metadata, including flags.
            template = headers.get(b"strings/fallout4_en" + kind.encode("ascii"))
            if not template or struct.unpack_from("<I", template)[0] != _stem_hash(b"fallout4_en"):
                raise ValueError(f"missing or invalid Base header for {kind}")
            stem = name.rsplit(b"/", 1)[1].rsplit(b".", 1)[0]
            header = struct.pack("<I", _stem_hash(stem)) + template[4:]
            if header[:12] in identities:
                raise ValueError(f"archive hash collision: {name!r}")
            identities.add(header[:12])
            extra.append((name, header))
            members[name] = data
    result = base_assets.pack(io.BytesIO(base), list(enumerate(rows)), members, extra_headers=extra)
    if ua.decode(result)[1] != members:
        raise ValueError("perk archive readback mismatch")
    return result
