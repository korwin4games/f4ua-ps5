"""Build or check the fixed Phase 1.2 ESP. Run as python -m tools.phase12."""
import argparse
import csv
import io
import mmap
from pathlib import Path
import struct
import tempfile
import zlib

from tools.phase12_inputs import ba2_directory, base_tables, coverage, file_sha, id_gaps, parse_tables, read_exact, sha
from tools.phase12_records import build, read_plugin, resolve, TARGETS, verify

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build" / "F4UAExtended.esp"
MASTER_SHA = "a3fa1e66d75f80f33f864bf471d25b27f48c1cdbb97acb55c4df83b64ccee1d9"
ARCHIVE_SHA = "7d3ba35ef66f83929f3607aea0b733df1de754b212c805f1fcd101f37adf87be"
ENGLISH_SHA = {
    ".dlstrings": "0378120d4d4cfea77f3b4caa10c5fc46680fd4246e7f88ccb676835a0bbbcb95",
    ".ilstrings": "e92c983b6860de06a6205f3ece937c0b1b2ead9cbb35ab06bf1173971950eb32",
    ".strings": "03b8eb754db47383b8fa164bec5b70b2e11a4a6b9f89728562b7437b793ec8a5",
}


def inputs(data, archive, tar):
    if file_sha(archive) != ARCHIVE_SHA:
        raise ValueError("F4UA archive differs from the reviewed input")
    original_raw, translated_raw = base_tables(data / "Fallout4 - Interface.ba2", archive, tar)
    if {kind: sha(table) for kind, table in original_raw.items()} != ENGLISH_SHA:
        raise ValueError("English table hashes differ from the reviewed build")
    english, ukrainian = map(parse_tables, (original_raw, translated_raw))
    with (data / "Fallout4.esm").open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as master:
        if sha(master) != MASTER_SHA:
            raise ValueError("Fallout4.esm hash differs from the reviewed build")
        _, _, records = read_plugin(master, master=True)
    mapping = {form: resolve(form, record.parts, english, ukrainian) for form, record in records.items()}
    return records, mapping, english, ukrainian


def check_voice_assets(path):
    voices = {f"sound/voice/fallout4.esm/playervoice{sex}01/001982e0_1.fuz".encode()
              for sex in ("male", "female")}
    with path.open("rb") as file:
        members = [row for row in ba2_directory(file) if row[0] in voices]
        if len(members) != len(voices) or {row[0] for row in members} != voices:
            raise ValueError("missing or duplicate stock voice for the selected INFO response")
        for name, offset, packed, size in members:
            file.seek(offset)
            raw = read_exact(file, packed or size)
            fuz = zlib.decompress(raw) if packed else raw
            if len(fuz) != size or len(fuz) < 12 or fuz[:8] != b"FUZE\x01\0\0\0":
                raise ValueError(f"invalid FUZ header {name!r}")
            audio = 12 + struct.unpack_from("<I", fuz, 8)[0]
            if fuz[audio:audio + 4] != b"RIFF" or fuz[audio + 8:audio + 12] != b"XWMA":
                raise ValueError(f"missing stock audio payload {name!r}")


def csv_bytes(rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def mapping_rows(records, mapping, *, private=False):
    rows = []
    for form, fields in mapping.items():
        target = TARGETS[form]
        parents = [f"{int.from_bytes(group[:4], 'little'):08X}" for group in records[form].path[1:]]
        for field in fields:
            row = dict(owner="Fallout4.esm", signature=target.sig.decode(), form_id=f"{form:08X}",
                       editor_id=target.edid, parent_forms="/".join(parents), field=field.path,
                       subrecord_index=field.index, table=field.kind[1:], string_id=f"{field.key:08X}",
                       result="inline" if field.key else "inline-empty")
            if private:
                row.update(english=field.english.decode(), ukrainian=field.ukrainian.decode())
            rows.append(row)
    return rows


def write_atomic(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    out = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temporary = Path(out.name)
    try:
        with out:
            out.write(data)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify", "reports"))
    parser.add_argument("--data", required=True, type=Path, help="installed base game's Data directory")
    parser.add_argument("--archive", type=Path, default=ROOT.parent / "F4UA.7z")
    parser.add_argument("--tar", default="tar", help="7z-capable bsdtar")
    parser.add_argument("--candidate", type=Path, help="verify this ESP (defaults to the build output)")
    args = parser.parse_args()
    if args.candidate and args.action != "verify":
        parser.error("--candidate applies to verify")
    records, mapping, en, ua = inputs(args.data, args.archive, args.tar)
    if args.action == "reports":
        for name, rows in [("phase12-mapping", mapping_rows(records, mapping)),
                           ("phase12-coverage", coverage(en, ua)),
                           ("phase12-id-gaps", id_gaps(en, ua))]:
            write_atomic(ROOT / "reports" / (name + ".csv"), csv_bytes(rows))
        return

    check_voice_assets(args.data / "Fallout4 - Voices.ba2")
    candidate = args.candidate or OUTPUT
    if args.action == "build":
        plugin = build(records, mapping)
        verify(plugin, records, mapping)
        write_atomic(OUTPUT, plugin)
        write_atomic(OUTPUT.parent / "phase12-expected.csv", csv_bytes(mapping_rows(records, mapping, private=True)))
    plugin = candidate.read_bytes()
    preserved = verify(plugin, records, mapping)
    print(f"{candidate}: {len(plugin)} bytes, SHA-256 {sha(plugin)}")
    print(f"{len(records)} overrides, {sum(map(len, mapping.values()))} localized slots, "
          f"{preserved} other subrecords identical, two stock player voice assets verified")


if __name__ == "__main__":
    main()
