"""One private Creation. Append reviewed DLC tables without importing any DLC records."""
import io
import json

from tools import base_assets, base_plugin, base_records, phase4321, phase53, phase54
from tools.phase12_inputs import ba2_directory, sha

OWNER = "DLCworkshop01.esm"
DLC_ARCHIVE = "F4UAWasteland - Main.ba2"
WW_SHA = phase4321.PACKAGES["workshop01"][phase4321.ww.ARCHIVE]
CREATION = "610b0330-cd94-4188-a6db-bfad24168fe9"


def verify_base(esp):
    records = base_records.records(esp, 0, len(esp))
    header = next(records, None)
    if not header or header[1] != b"TES4":
        raise ValueError("missing Base TES4")
    meta = esp[header[3]:header[4]]
    masters = [meta[i:j] for tag, _, i, j in base_records.fields(meta) if tag == b"MAST"]
    if masters != [b"Fallout4.esm\x00"]:
        raise ValueError("expected only Fallout4.esm")
    for path, _, detail, _, _ in records:
        if base_plugin.form_id(detail) == base_plugin.MQ101 or any(
                base_plugin.group_kind(g) == 10 and int.from_bytes(g[:4], "little") == base_plugin.MQ101
                for g in path):
            raise ValueError("MQ101 or its child group overridden")


def decode(blob):
    stream = io.BytesIO(blob)
    rows = list(ba2_directory(stream))
    members = {r[0]: base_assets.extract(stream, r) for r in rows}
    if len(members) != len(rows):
        raise ValueError("duplicate archive member")
    return rows, members


def combine(base, additions):
    """Append complete per-master sets, keeping original BA2 hashes and directory metadata."""
    rows, members = decode(base)
    extra = []
    for owner, blob, count in additions:
        incoming, tables = decode(blob)
        if set(tables) != set(phase4321.audit.table_names(owner)):
            raise ValueError(f"unexpected table paths for {owner}")
        if members.keys() & tables.keys():
            raise ValueError(f"archive member collision for {owner}")
        parsed = phase4321.tables(blob, owner)
        if sum(map(len, parsed.values())) != count:
            raise ValueError(f"wrong ID count for {owner}")
        members.update(tables)
        extra.extend(base_assets.directory_headers(io.BytesIO(blob), enumerate(incoming)))
    result = base_assets.pack(io.BytesIO(base), list(enumerate(rows)), members, extra_headers=extra)
    if decode(result)[1] != members:
        raise ValueError("unified BA2 round-trip mismatch")
    return result


def wasteland(base, module, *, playstation=False):
    expected = phase54.PLAYSTATION_SHA if playstation else phase54.GENERAL_SHA
    if sha(base) != expected or sha(module) != WW_SHA:
        raise ValueError("unrecognized Base or Wasteland archive")
    return combine(base, [(OWNER, module, 619)])


def products(base, dlc, platform, archive2):
    pc = base / "pc/Data"
    esp = phase53.checked(pc / phase54.PLUGIN, phase54.SAFE_ESP_SHA)
    verify_base(esp)
    module = phase53.checked(dlc / DLC_ARCHIVE, WW_SHA)
    general = wasteland((pc / phase54.ARCHIVE).read_bytes(), module)
    payload = {phase54.PLUGIN: esp, phase54.ARCHIVE: general}
    selection = {"pc": phase54.ARCHIVE}
    if platform == "all":
        if not archive2 or not archive2.is_absolute():
            raise ValueError("all requires absolute --archive2")
        ps = base / "ps5/Data"
        phase53.checked(ps / phase54.PLUGIN, phase54.SAFE_ESP_SHA)
        phase53.checked(ps / phase54.ARCHIVE, phase54.GENERAL_SHA)
        payload[phase54.PLAYSTATION_ARCHIVE] = wasteland(
            (ps / phase54.PLAYSTATION_ARCHIVE).read_bytes(), module, playstation=True)
        xbox = phase54.build_xbox_archive(general, archive2)
        if decode(xbox)[1] != decode(general)[1]:
            raise ValueError("unified Xbox payload mismatch")
        payload[phase54.XBOX_ARCHIVE] = xbox
        selection.update(ps5=phase54.PLAYSTATION_ARCHIVE, xbox=phase54.XBOX_ARCHIVE)
    files = {"ck/Data/" + name: data for name, data in payload.items()}
    files["pc/F4UA-Unified-0.7.0.zip"] = phase54.mod_manager_zip(payload)
    report = {"candidate": "0.7.0", "experimental": True, "creation": CREATION,
              "plugin": phase54.PLUGIN, "masters": ["Fallout4.esm"], "archives": selection,
              "mq101_override": False, "runtime": "unverified", "table_owner": OWNER, "source_sha256": WW_SHA,
              "tables": {kind: len(values) for kind, values in phase4321.tables(general, OWNER).items()},
              "members": {t: len(decode(payload[n])[0]) for t, n in selection.items()},
              "sha256": {name: sha(data) for name, data in files.items()}}
    files["manifest.json"] = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    return files
