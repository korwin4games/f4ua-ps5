"""Read-only Phase 4.1 reconnaissance of the six official Fallout 4 DLCs.

This is an audit, not a converter or an installer. The base-game schema is a
hypothesis to measure on DLC records; an audit never certifies an ESP.
"""
import argparse
from collections import Counter
import json
import mmap
import os
from pathlib import Path
import struct
import subprocess
import zlib

from tools import base_records, poc
from tools.phase12 import ARCHIVE_SHA, MASTER_SHA, ROOT
from tools.phase12_inputs import ba2_directory, coverage, file_sha, parse_tables, read_exact, sha
from tools.tables import KINDS, TOKEN

MODULES = {
    "robot": "DLCRobot.esm",
    "workshop01": "DLCworkshop01.esm",
    "coast": "DLCCoast.esm",
    "workshop02": "DLCworkshop02.esm",
    "workshop03": "DLCworkshop03.esm",
    "nukaworld": "DLCNukaWorld.esm",
}
BASE = "Fallout4.esm"
ROBOT_VOICE = "dlcrobot - voices_en.ba2"
OFFICIAL = {name.casefold(): name for name in (BASE, *MODULES.values())}


def index_data(data):
    """Reject case collisions instead of picking a different file on Windows."""
    result = {}
    for path in sorted(data.iterdir(), key=lambda p: p.name):
        if path.suffix.casefold() not in (".esm", ".ba2") or not path.is_file():
            continue
        key = path.name.casefold()
        if key in result:
            raise ValueError(f"ambiguous Data filenames: {result[key].name}, {path.name}")
        result[key] = path
    return result


def table_names(owner):
    stem = Path(owner).stem.lower()
    return {f"strings/{stem}_en{kind}".encode("ascii"): kind for kind in KINDS}


def english_tables(files, owner, *, robot_voice_sha256=None):
    """Find exactly one archived English member per kind; never use loose mods."""
    prefix = Path(owner).stem.casefold() + " - "
    names = table_names(owner)
    result, origins = {}, {}
    for key, archive in files.items():
        if not (key.startswith(prefix) and key.endswith(".ba2")):
            continue
        with archive.open("rb") as stream:
            magic, version, kind = struct.unpack("<4sI4s", read_exact(stream, 12))
            if magic != b"BTDX":
                raise ValueError(f"not a BA2: {archive.name}")
            # The author independently listed the unsupported Automatron v7
            # English voice archive. Do not guess the v7 directory layout or
            # silently exclude archives on the basis of a filename.
            if key == ROBOT_VOICE and robot_voice_sha256 is not None:
                if (version, kind) != (7, b"GNRL") or file_sha(archive) != robot_voice_sha256:
                    raise ValueError("verified Robot voice archive header/hash changed")
                continue
            if kind == b"DX10":
                continue
            stream.seek(0)
            for name, offset, packed, size in list(ba2_directory(stream)):
                if name not in names:
                    continue
                kind = names[name]
                if kind in result:
                    raise ValueError(f"duplicate English {owner} {kind}")
                stream.seek(offset)
                raw = read_exact(stream, packed or size)
                raw = zlib.decompress(raw) if packed else raw
                if len(raw) != size:
                    raise ValueError(f"invalid English table size {owner} {kind}")
                result[kind] = raw
                origins[kind] = archive.name
    if result.keys() != KINDS:
        raise ValueError(f"missing archived English tables for {owner}: {sorted(KINDS - result.keys())}")
    return result, origins


def translated_tables(archive, tar, owner):
    return {kind: subprocess.check_output([tar, "-xOf", str(archive.resolve()), name.decode("ascii")])
            for name, kind in sorted(table_names(owner).items())}


def dependencies(master, owner):
    """Read the exact file-relative master index order from TES4.MAST/DATA."""
    detail, meta, _ = poc.record(master, 0, b"TES4")
    flags, = struct.unpack_from("<I", detail)
    if flags & 0x81 != 0x81 or flags & 0x200:
        raise ValueError(f"expected a full localized ESM: {owner}")
    parts = [(tag, meta[value:stop]) for tag, _, value, stop in base_records.fields(meta)]
    ordered = []
    for i, (tag, value) in enumerate(parts):
        if tag != b"MAST":
            continue
        if not value.endswith(b"\0") or b"\0" in value[:-1]:
            raise ValueError(f"invalid MAST name: {owner}")
        name = OFFICIAL.get(value[:-1].decode("ascii").casefold())
        if name is None or name == owner or name in ordered:
            raise ValueError(f"unknown or duplicate dependency: {owner}")
        if i + 1 >= len(parts) or parts[i + 1][0] != b"DATA" or len(parts[i + 1][1]) != 8:
            raise ValueError(f"missing MAST/DATA pair: {owner}")
        ordered.append(name)
    if (owner == BASE and ordered) or (owner != BASE and BASE not in ordered):
        raise ValueError(f"unexpected base dependency: {owner}")
    return ordered


def master_graph(files, owners):
    result, active = {}, set()

    def visit(name):
        if name in active:
            raise ValueError(f"cyclic master dependency: {name}")
        if name in result:
            return
        path = files.get(name.casefold())
        if path is None:
            raise ValueError(f"missing required master: {name}")
        active.add(name)
        with path.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as master:
            direct = dependencies(master, name)
            result_hash = sha(master)
        for dep in direct:
            visit(dep)
        active.remove(name)
        result[name] = {"sha256": result_hash, "masters": direct}

    for name in owners:
        visit(name)
    return result


def table_report(english, ukrainian):
    # Even F4UA-only IDs must have intact UTF-8. No text leaves the audit.
    for kind, table in ukrainian.items():
        for key, value in table.items():
            try:
                decoded = value.decode("utf-8")
            except UnicodeDecodeError:
                raise ValueError(f"invalid F4UA UTF-8 {kind} {key:08X}") from None
            if "\ufffd" in decoded or "\0" in decoded:
                raise ValueError(f"damaged F4UA text {kind} {key:08X}")
    rows = coverage(english, ukrainian)
    for row in rows:
        kind = "." + row["kind"]
        original, target = english[kind], ukrainian[kind]
        row["english_only_ids"] = [f"{k:08X}" for k in sorted(original.keys() - target.keys())]
        row["f4ua_only_ids"] = [f"{k:08X}" for k in sorted(target.keys() - original.keys())]
        invalid, blank, tokens = [], [], []
        for key, value in sorted(original.items()):
            try:
                source = value.decode("utf-8")
            except UnicodeDecodeError:
                invalid.append(f"{key:08X}")
                continue
            if key not in target:
                continue
            translated = target[key].decode("utf-8")
            if source.strip() and not translated.strip():
                blank.append(f"{key:08X}")
            if TOKEN.findall(source) != TOKEN.findall(translated):
                tokens.append(f"{key:08X}")
        row.update(english_invalid_utf8=len(invalid), english_invalid_utf8_ids=invalid,
                   newly_blank_ids=blank, token_difference_ids=tokens)
    return rows


def scan(master, owner, ordered, english, ukrainian):
    """Keep the string-table owner distinct from a record's FormID owner."""
    owners = [*ordered, owner]
    seen, mapped = set(), {kind: set() for kind in KINDS}
    records_by_sig, record_owners, counts = Counter(), Counter(), Counter()
    issues = []
    for path, sig, detail, start, stop in base_records.records(master, 0, len(master)):
        if sig == b"TES4":
            if start != poc.HEADER.size or path:
                raise ValueError("unexpected nested TES4")
            continue
        flags, form = struct.unpack_from("<II", detail)
        index = form >> 24
        if not path or index >= len(owners) or form in seen or not (form & 0xFFFFFF):
            raise ValueError(f"ambiguous or invalid record identity: {owner} {form:08X}")
        seen.add(form)
        record_owner = owners[index]
        records_by_sig[sig.decode("ascii")] += 1
        record_owners[record_owner] += 1
        if flags & 0x20:
            counts["deleted_records"] += 1
            continue
        if sig not in base_records.SCHEMA:
            counts["records_outside_base_schema"] += 1
            continue
        raw = base_records.payload(master, detail, start, stop)
        context = {"table_owner": owner, "form_owner": record_owner,
                   "form_id": f"{form:08X}", "signature": sig.decode("ascii"),
                   "group_path": [g.hex() for g in path]}
        try:
            slots = base_records.localized(sig, raw)
        except (ValueError, struct.error, IndexError) as exc:
            # A different schema must be reviewed; never infer text from a 4-byte field.
            counts["schema_errors"] += 1
            issues.append({**context, "issue": "schema_error", "detail": str(exc)})
            continue
        occurrences = Counter()
        for tag, offset, _, _, kind, key in slots:
            occurrence = occurrences[tag]
            occurrences[tag] += 1
            counts["localized_fields"] += 1
            if not key:
                counts["empty_fields"] += 1
                continue
            if key in english[kind]:
                mapped[kind].add(key)
                if key in ukrainian[kind]:
                    counts["shared_fields"] += 1
                    if english[kind][key] != ukrainian[kind][key]:
                        counts["changed_fields"] += 1
                    continue
                issue = "missing_translation"
            else:
                issue = "unresolved_english_id"
            counts[issue] += 1
            issues.append({**context, "issue": issue, "field": tag.decode("ascii"),
                           "occurrence": occurrence, "field_offset": offset,
                           "table": kind[1:], "string_id": f"{key:08X}"})
    return {"records": len(seen), "record_signatures": dict(records_by_sig),
            "form_owners": dict(record_owners), "counts": dict(counts),
            "mapped_english_ids": {kind: len(keys) for kind, keys in mapped.items()},
            "unmapped_english_ids": {kind: [f"{key:08X}" for key in sorted(english[kind].keys() - mapped[kind])]
                                     for kind in sorted(KINDS)},
            "issues": issues}


def audit(data, archive, tar, modules, *, robot_voice_sha256=None):
    archive_hash = file_sha(archive)
    if archive_hash != ARCHIVE_SHA:
        raise ValueError("F4UA archive differs from the reviewed input")
    files = index_data(data)
    owners = [MODULES[module] for module in modules]
    if robot_voice_sha256 is not None and (MODULES["robot"] not in owners or ROBOT_VOICE not in files):
        raise ValueError("verified Robot voice exclusion requires the actual archive and Robot module")
    graph = master_graph(files, owners)
    output = {"status": "audit_only_not_build_approval", "f4ua_sha256": archive_hash,
              "base_matches_pinned": graph[BASE]["sha256"] == MASTER_SHA,
              "masters": graph, "modules": {}}
    for owner in owners:
        raw_en, origins = english_tables(files, owner, robot_voice_sha256=robot_voice_sha256)
        raw_ua = translated_tables(archive, tar, owner)
        en, ua = map(parse_tables, (raw_en, raw_ua))
        tables = table_report(en, ua)
        with files[owner.casefold()].open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as master:
            if sha(master) != graph[owner]["sha256"]:
                raise ValueError(f"master changed during audit: {owner}")
            mapping = scan(master, owner, graph[owner]["masters"], en, ua)
        output["modules"][owner] = {
            "english_sha256": {kind: sha(raw) for kind, raw in raw_en.items()},
            "f4ua_sha256": {kind: sha(raw) for kind, raw in raw_ua.items()},
            "english_archive": origins, "tables": tables, "mapping": mapping,
        }
    if robot_voice_sha256 is not None:
        output["operator_verified_voice_exclusion"] = {"name": ROBOT_VOICE, "version": 7,
                                                       "sha256": robot_voice_sha256}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="licensed Windows Fallout 4 Data directory")
    parser.add_argument("--archive", type=Path, default=Path(os.environ.get("F4UA_ARCHIVE", ROOT.parent / "F4UA.7z")))
    parser.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"), help="7z-capable bsdtar")
    parser.add_argument("--module", action="append", choices=MODULES, help="repeat to select DLCs (default: all six)")
    parser.add_argument("--robot-voice-sha256", help="exclude only the independently verified v7 Robot voice-only archive by SHA-256")
    args = parser.parse_args()
    modules = tuple(dict.fromkeys(args.module or MODULES))
    try:
        result = audit(args.data, args.archive, args.tar, modules, robot_voice_sha256=args.robot_voice_sha256)
    except (OSError, ValueError, struct.error, zlib.error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"DLC audit stopped: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
