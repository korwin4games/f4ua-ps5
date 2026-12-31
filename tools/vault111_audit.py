"""Read-only local comparison of Vault 111 text inputs. No console runtime verdict."""
import argparse
from collections import Counter
import json
import mmap
from pathlib import Path

from tools import base_plugin as bp, base_records as br, phase42, phase4321, phase53, phase54
from tools import unified_archive as ua
from tools.phase12_inputs import file_sha, sha


def references(master):
    for path, sig, detail, start, end in br.records(master, 0, len(master)):
        form = bp.form_id(detail)
        if form == bp.MQ101 or any(bp.group_kind(g) == 10 and int.from_bytes(g[:4], "little") == bp.MQ101
                                   for g in path):
            scope = "MQ101"
        elif sig == b"LSCR":
            scope = "LSCR"
        elif sig == b"CELL":
            scope = "Vault111_CELL"
        else:
            continue
        raw = br.payload(master, detail, start, end)
        if sig == b"CELL" and not any(tag == b"EDID" and b"vault111" in raw[i:j].lower()
                                      for tag, _, i, j in br.fields(raw)):
            continue
        if sig not in br.SCHEMA:
            continue
        for tag, _, _, _, kind, key in br.localized(sig, raw):
            if key:
                yield scope, form, sig.decode(), tag.decode(), kind, key


def compare(before, after):
    pc, ps = (ua.decode(b)[1] for b in (before, after))
    return {k.decode("ascii"): [sha(pc[k]) if k in pc else None, sha(ps[k]) if k in ps else None]
            for k in sorted(pc.keys() | ps.keys()) if pc.get(k) != ps.get(k)}


def audit(master, old, ps, unified):
    if file_sha(master) != phase42.MASTER_SHA:
        raise ValueError("unrecognized Fallout4.esm")
    esp = phase53.checked(old / phase54.PLUGIN, phase42.BASE_ESP_SHA)
    ua.verify_base(esp)
    new = phase53.checked(unified / phase54.PLUGIN, phase54.SAFE_ESP_SHA)
    ua.verify_base(new)
    if phase4321.strip(esp) != new:
        raise ValueError("unexpected Base ESP changes")
    pc = phase53.checked(old / phase54.ARCHIVE, phase54.GENERAL_SHA)
    playstation = phase53.checked(ps, phase54.PLAYSTATION_SHA)
    changes = {}
    for name, original in ((phase54.ARCHIVE, pc), (phase54.PLAYSTATION_ARCHIVE, playstation)):
        updated = (unified / name).read_bytes()
        diff = compare(original, updated)
        expected = {n.decode() for n in phase4321.audit.table_names(ua.OWNER)}
        if diff.keys() != expected or any(a is not None or b is None for a, b in diff.values()):
            raise ValueError(f"unexpected delta: {name}")
        changes[name] = diff
    tables = [phase4321.tables(blob, "Fallout4.esm") for blob in (pc, playstation)]
    overrides = {bp.form_id(h) for path, _, h, _, _ in br.records(esp, 0, len(esp)) if path}
    rows = []
    with master.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
        for scope, form, sig, field, kind, key in references(data):
            values = [t[kind].get(key) for t in tables]
            rows.append(dict(scope=scope, form=f"{form:08X}", signature=sig, field=field, table=kind,
                             string_id=f"{key:08X}", esp_override=form in overrides,
                             lengths=[len(v) if v is not None else None for v in values],
                             missing_or_different=None in values or values[0] != values[1]))
    if not any(r["scope"] == "MQ101" for r in rows):
        raise ValueError("missing prologue references")
    return dict(console_runtime="unverified", cause="unknown", unified_delta=changes,
                pc_vs_ps=compare(pc, playstation), references=rows,
                scope_counts=dict(Counter(r["scope"] for r in rows)),
                flagged=sum(r["missing_or_different"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("master", "old", "ps", "unified"):
        parser.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(**vars(args)), indent=2))
