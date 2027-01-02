"""Private Wasteland Workshop text delta against the installed 0.7.0 H3 release."""
import argparse
import io
import json
import re
import os
from pathlib import Path
import subprocess
import zipfile

from tools import base_assets, base_records, current_package, perks070, phase42 as pilot
from tools import phase4_audit as audit, phase54 as pkg, ps4_diagnostics, table_syntax
from tools import unified_archive as ua, subtitles071 as subtitles
from tools.phase12_inputs import file_sha, parse_tables, sha
from tools.run_profile import child, directory, regular, require

LABEL = "candidate"
DATA = "ck/Data/"
ZIP = "pc/F4UA-0.7.1.zip"
SOURCE = {
    pkg.PLUGIN: "2b9bc54870c58c1471e215670460f26ce09bd4659fb5480c226275c6689d8143",
    pkg.ARCHIVE: "adbcf2ac7d0e2cb739ce2e3be66a4c36e3e57e5e51137c07515b1d5fdcb1f174",
    pkg.PLAYSTATION_ARCHIVE: "5d821f7e8bde42689efdb1195c983d251b70e39c05419336dcefdf45e7c632e6",
    pkg.XBOX_ARCHIVE: "ebc21fa85b5796be6c7eb24bcccf18336bd82d52aca804eaf13b48eafe0de5f9",
}
# DLCworkshop01.esm STRINGS -> local ObjectID, FULL display text. No load-order prefix.
NAMES = {
    0x1E3: (0xA93, "Пружинна пастка"),
    0x1F4: (0xC06, "Пружинна пастка з живленням"),
    0x1B3: (0xCB5, "Майстерня — виявлення живих істот"),
    0x2AC: (0xE7F, "Вантаж бетону — 100"),
    0x2A9: (0xE80, "Вантаж бетону — 200"),
}
PATHS = audit.table_names(ua.OWNER)


def source(parent):
    root = directory(parent, "baseline")
    data = directory(directory(root, "ck"), "Data")
    result = {}
    for name, digest in SOURCE.items():
        blob = regular(data / name).read_bytes()
        require(sha(blob) == digest, f"0.7.0 source mismatch: {name}")
        result[name] = blob
    return result


def tables(members):
    values = parse_tables({kind: members[path] for path, kind in PATHS.items()})
    require({k: len(v) for k, v in values.items()} == pilot.EXPECTED_COUNTS, "Workshop inventory drift")
    return values


def plan(master, english, ukrainian, prior):
    require(sha(master) == pilot.PILOT_MASTER_SHA, "unexpected Workshop master")
    records = pilot.index_records(master, pilot.MASTERS)
    require(all(prior[k].keys() == english[k].keys() == ukrainian[k].keys() for k in prior),
            "Workshop ID mismatch")
    edits = {}
    for sid, (local, text) in NAMES.items():
        record = records[ua.OWNER, local]
        slots = base_records.localized(record[1], pilot.payload(master, record))
        require([(k, i) for tag, _, _, _, k, i in slots if tag == b"FULL"] == [(".strings", sid)],
                f"unexpected FULL binding {local:06X}")
        old = prior[".strings"][sid]
        require(old == ukrainian[".strings"][sid] and old != text.encode(), f"unexpected label {sid:08X}")
        table_syntax.check_field(english[".strings"][sid].decode(), text)
        edits[".strings", sid] = text.encode()
    # Admit only the two pinned INFO.NAM1[0] display tokens. The shared syntax policy stays strict.
    cues = pilot.cue_report(pilot.format_issues(english, ukrainian), records, master, english, ukrainian)
    for cue in cues:
        kind, sid = cue["table"], int(cue["id"], 16)
        old, new = prior[kind][sid], ukrainian[kind][sid]
        require(old == english[kind][sid] and new != old, "changed cue source")
        table_syntax.check_field(old.decode(), new.decode(), tuple(cue["display_contract"]))
        edits[kind, sid] = new
    return edits


def review(master, english, prior, edits, *, masters=pilot.MASTERS):
    """Private field-by-field comparison. Keep the printed report out of Git."""
    refs = {}
    for (owner, local), rec in pilot.index_records(master, masters).items():
        if rec[1] not in base_records.SCHEMA or int.from_bytes(rec[2][:4], "little") & 0x20:
            continue
        for tag, _, _, _, kind, sid in base_records.localized(rec[1], pilot.payload(master, rec)):
            if sid:
                refs.setdefault((kind, sid), []).append(
                    f"{owner}:{local:06X} {rec[1].decode()}.{tag.decode()}")
    rows = []
    for kind, values in sorted(prior.items()):
        for sid, old in sorted(values.items()):
            key = kind, sid
            rows.append(dict(kind=kind, id=f"{sid:08X}", bindings=refs.get(key, []),
                             original=english[kind][sid].decode(), before=old.decode(),
                             after=edits.get(key, old).decode(), changed=key in edits))
    return pilot.json_bytes(rows)


def corrections(raw, rows):
    """Only reviewed Workshop descriptions and terminal text, bound to the RC1 review."""
    items = json.loads(raw.decode("utf-8-sig"))
    require(isinstance(items, list) and items, "empty RC2 correction list")
    lookup = {(r["kind"], r["id"]): r for r in rows}
    extra = {}
    for item in items:
        require(isinstance(item, dict) and set(item) == {"kind", "id", "bindings", "before", "original", "after"},
                "expected RC2 review fields")
        kind, sid = item["kind"], item["id"]
        require(isinstance(sid, str) and re.fullmatch("[0-9A-F]{8}", sid)
                and kind in (".strings", ".dlstrings"), "invalid correction key")
        key = kind, int(sid, 16)
        row = lookup.get((kind, sid))
        require(row and not row["changed"] and key not in extra and key not in pilot.UNMAPPED
                and all(item[k] == row[k] for k in ("bindings", "before", "original")), "stale or duplicate correction")
        require(row["bindings"] and all(ref.startswith(ua.OWNER + ":") and
                (ref.endswith(".DESC") or " TERM." in ref) for ref in row["bindings"]), "unapproved binding")
        new = item["after"]
        require(isinstance(new, str) and new.strip() and new != row["before"] and
                chr(0) not in new and re.search("[А-Яа-яІіЇїЄєҐґ]", new), "invalid replacement")
        table_syntax.check_field(row["original"], new)
        extra[key] = new.encode()
    return extra


def patch(blob, prior, edits, hud_report=None, extra=None):
    rows, members = ua.decode(blob)
    require(tables(members) == prior, "platform table mismatch")
    expected = {k: dict(v) for k, v in prior.items()}
    scope = {(".strings", sid) for sid in NAMES} | pilot.CUES.keys()
    require(edits.keys() == scope, "unexpected edit set")
    if extra:
        require(not (extra.keys() & scope), "overlapping RC2 edits")
        edits = {**edits, **extra}
    for (kind, sid), raw in edits.items():
        require(raw and raw != prior[kind][sid], "empty or unchanged edit")
        expected[kind][sid] = raw
    for path, kind in PATHS.items():
        if expected[kind] != prior[kind]:
            members[path] = base_assets.encode_table(kind, expected[kind])
    hud = subtitles.sub.HUD
    require(hud in members, "missing H3 HUD")
    members[hud], details = subtitles.patch(members[hud])
    if hud_report is not None:
        hud_report.update(details)
    packed = base_assets.pack(io.BytesIO(blob), list(enumerate(rows)), members)
    new_rows, decoded = ua.decode(packed)
    require(decoded == members and [r[0] for r in rows] == [r[0] for r in new_rows]
            and tables(decoded) == expected, "archive readback mismatch")
    for owner in (audit.BASE, "DLCNukaWorld.esm"):
        path = next(k for k, v in audit.table_names(owner).items() if v == ".strings")
        perk = parse_tables({".strings": decoded[path]})[".strings"].get(0x31954, b"")
        require(sha(perk) == perks070.WHISPERER, f"emitter perk mismatch: {owner}")
    return packed


RC2_PC = "a704ef80e9a3a530f3d4a5c61e5e74b81f34f86eec6e3db5ac2d04e1511da98e"


def pinned(parent, *, capture=False):
    """Keep one immutable private input independent of candidate and QA rotation."""
    inputs = directory(parent, "inputs", create=capture)
    root = directory(inputs, "workshop", create=capture)
    target = child(root, RC2_PC + ".ba2")
    if capture and not target.exists():
        candidate = directory(directory(directory(parent, LABEL), "ck"), "Data")
        raw = regular(child(candidate, pkg.ARCHIVE)).read_bytes()
        require(sha(raw) == RC2_PC, "expected the verified RC2 PC archive")
        with target.open("xb") as stream:
            stream.write(raw)
    raw = regular(target).read_bytes()
    require(sha(raw) == RC2_PC, "private RC2 input mismatch")
    return ua.decode(raw)[1]


def recover_edits(members, rows):
    """Recover only the reviewed delta. Recheck ownership and syntax against the master."""
    actual = {(kind, sid): text for kind, table in tables(members).items()
              for sid, text in table.items()}
    items = []
    for row in rows:
        key = row["kind"], int(row["id"], 16)
        require(key in actual, "RC2 ID mismatch")
        text = actual.pop(key).decode()
        if row["changed"]:
            require(text == row["after"], "RC1 translation drift")
        elif text != row["before"]:
            item = dict(row, after=text)
            del item["changed"]
            items.append(item)
    require(not actual and len(items) == 23, "expected exactly 23 RC2 edits")
    return corrections(pilot.json_bytes(items), rows)


def products(parent, data, archive, tar, archive2, *, review_only=False):
    original = source(parent)
    prior = tables(ua.decode(original[pkg.ARCHIVE])[1])
    files = audit.index_data(data)
    master = files[ua.OWNER.casefold()].read_bytes()
    raw_en, _ = audit.english_tables(files, ua.OWNER)
    require(file_sha(archive) == pilot.ARCHIVE_SHA, "unexpected F4UA archive")
    raw_ua = audit.translated_tables(archive, tar, ua.OWNER)
    require(pilot.hashes(raw_ua) == pilot.UA_SHA, "unexpected F4UA tables")
    english = parse_tables(raw_en)
    edits = plan(master, english, parse_tables(raw_ua), prior)
    control = pinned(parent)
    extra = recover_edits(control, json.loads(review(master, english, prior, edits)))
    require(len(edits) == 7, "expected seven RC1 edits")
    if review_only:
        return review(master, english, prior, {**edits, **extra})
    hud_reports = {}
    payload = {pkg.PLUGIN: original[pkg.PLUGIN]}
    for name in (pkg.ARCHIVE, pkg.PLAYSTATION_ARCHIVE):
        payload[name] = patch(original[name], prior, edits, hud_reports.setdefault(name, {}), extra)
    pc = ua.decode(payload[pkg.ARCHIVE])[1]
    hud = subtitles.sub.HUD
    require(hud in control and pc[hud] != control[hud] and
            pc == {**control, hud: pc[hud]}, "unexpected PC delta from RC2")
    require(archive2.is_absolute() and archive2.name.lower() == "archive2.exe", "expected CK Archive2.exe")
    xbox = pkg.build_xbox_archive(payload[pkg.ARCHIVE], regular(archive2))
    require(ua.decode(xbox)[1] == ua.decode(payload[pkg.ARCHIVE])[1], "Xbox mismatch")
    hud_reports[pkg.XBOX_ARCHIVE] = hud_reports[pkg.ARCHIVE]
    payload[pkg.XBOX_ARCHIVE] = xbox
    output = {DATA + n: b for n, b in payload.items()}
    output[ZIP] = pkg.mod_manager_zip(payload)
    with zipfile.ZipFile(io.BytesIO(output[ZIP])) as z:
        require(z.namelist() == list(pkg.NAMES["pc"]) and all(z.read(n) == payload[n] for n in z.namelist()),
                "PC ZIP mismatch")
    inventory = []
    edits = {**edits, **extra}
    for kind, values in sorted(prior.items()):
        for sid, old in sorted(values.items()):
            new = edits.get((kind, sid), old)
            inventory.append(dict(kind=kind, id=f"{sid:08X}", before=sha(old), after=sha(new),
                                  changed=old != new, same_as_english=new == english[kind][sid]))
    report = dict(case=LABEL, private=True, version="0.7.1", source_sha256=SOURCE, subtitles=hud_reports,
                  sha256={k: sha(v) for k, v in output.items()}, inventory=inventory)
    report.update(revision="RC4", rc2_pc_sha256=RC2_PC, additional_changes=len(extra))
    output["manifest.json"] = pilot.json_bytes(report)
    output["SHA256SUMS"] = "".join(f"{sha(v)}  {k}\n" for k, v in sorted(output.items())).encode()
    return output


def run(args):
    build = directory(pkg.ROOT, "build")
    parent = directory(build, "artifacts")
    exe = args.archive2 or args.data.parent / "Tools/Archive2/Archive2.exe"
    if args.action == "inspect-hud":
        original = source(parent)
        reports = {}
        for name in (pkg.ARCHIVE, pkg.PLAYSTATION_ARCHIVE, pkg.XBOX_ARCHIVE):
            movie = ua.decode(original[name])[1][subtitles.sub.HUD]
            _, reports[name] = subtitles.patch(movie)
        print(json.dumps(reports, indent=2))
        return
    if args.action == "pin":
        pinned(parent, capture=True)
        print("Verified private Workshop input", RC2_PC)
        return
    if args.action == "review":
        print(products(parent, args.data, args.archive, args.tar, exe, review_only=True).decode("ascii"), end="")
        return
    files = products(parent, args.data, args.archive, args.tar, exe)
    ps4_diagnostics.finish_control(parent, child(parent, LABEL), files, args.action)
    meta, current = current_package.read_current(directory(build, "current"))
    require(meta["package"] == LABEL and meta["previous"] == SOURCE and
            current == {name: files[DATA + name] for name in SOURCE}, "wrong current package")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("inspect-hud", "pin", "review", "build", "verify"))
    parser.add_argument("--data", type=Path, default=Path(os.environ.get("F4UA_DATA", pkg.DEFAULT_DATA)))
    parser.add_argument("--archive", type=Path, default=Path(os.environ.get("F4UA_ARCHIVE", pkg.ROOT.parent / "F4UA.7z")))
    parser.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"))
    parser.add_argument("--archive2", type=Path)
    try:
        run(parser.parse_args())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"0.7.1 stopped: {exc}\n")
