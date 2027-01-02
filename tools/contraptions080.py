"""Private 0.8.0 candidate. Extend the installed 0.7.1 RC4 without a DLC plugin."""
import argparse
from collections import Counter
import io
import json
import os
import re
from pathlib import Path
import subprocess
import zipfile

from tools.ck_warnings import check_dlc
from tools import current_package as current, phase43, phase432, phase4321, phase54 as pkg
from tools import phase4326, phase4_audit as audit, ps4_diagnostics, unified_archive as ua, workshop071 as ww
from tools.phase12_inputs import file_sha, parse_tables, sha
from tools.run_profile import child, directory, lock, regular, require

OWNER = phase432.CONTRAPTIONS
MODULE_SHA = phase432.HASHES[phase432.ARCHIVE]
COUNTS = {".strings": 1310, ".dlstrings": 77, ".ilstrings": 0}
ZIP = "pc/F4UA-0.8.0.zip"
PIN = "published071.json"


def inputs(parent, create=False):
    return directory(directory(parent, "inputs", create=create), "workshop", create=create)


def released(root):
    """Read RC4 from the candidate slot before promotion or baseline afterwards."""
    manifest = regular(child(root, "manifest.json")).read_bytes()
    report = json.loads(manifest)
    require(report["version"] == "0.7.1" and report["revision"] == "RC4" and
            report["source_sha256"] == ww.SOURCE and report["rc2_pc_sha256"] == ww.RC2_PC
            and report["additional_changes"] == 23, "expected RC4 manifest")
    data = directory(directory(root, "ck"), "Data")
    require({p.name for p in data.iterdir()} == current.ALL, "unexpected baseline files")
    payload = {n: regular(child(data, n)).read_bytes() for n in current.ALL}
    hashes = {n: sha(v) for n, v in payload.items()}
    require(hashes[pkg.PLUGIN] == ww.SOURCE[pkg.PLUGIN] and all(
        report["sha256"][ww.DATA+n] == digest for n, digest in hashes.items()), "RC4 hash drift")
    require(file_sha(regular(child(directory(root, "pc"), Path(ww.ZIP).name))) ==
            report["sha256"][ww.ZIP], "RC4 ZIP drift")
    ua.verify_base(payload[pkg.PLUGIN])
    inventory = report["inventory"]
    require(len(inventory) == 619 and sum(r["changed"] for r in inventory) == 30,
            "RC4 Workshop corrections mismatch")
    for name in current.ALL - {pkg.PLUGIN}:
        members = ua.decode(payload[name])[1]
        tables = ww.tables(members)
        require({(k, sid, sha(v)) for k, values in tables.items() for sid, v in values.items()} ==
                {(r["kind"], int(r["id"], 16), r["after"]) for r in inventory}, "RC4 Workshop drift")
        require(sha(members[ww.subtitles.sub.HUD]) == report["subtitles"][name]["after_sha256"],
                "RC4 HUD mismatch")
    return payload, dict(sha256=hashes, manifest_sha256=sha(manifest))


def pin(parent, data):
    """Capture the installed release before moving either slot. No automatic retirement."""
    build = parent.parent
    state = directory(build, "profile-state")
    with lock(state):
        require(not child(state, "pending.json").exists(), "pending transaction")
        target = child(inputs(parent, True), PIN)
        payload, identity = released(directory(parent, ww.LABEL))
        meta, handoff = current.read_current(directory(build, "current"))
        receipt = json.loads(regular(child(state, "ck-installed.json")).read_bytes())
        require(meta["package"] == ww.LABEL and handoff == payload and
                receipt["destination"] == str(data.resolve()) and receipt["sha256"] == identity["sha256"],
                "installed receipt or current differs from RC4")
        for name, blob in payload.items():
            require(regular(child(data, name)).read_bytes() == blob, "installed RC4 differs")
        if not target.exists():
            with target.open("xb") as stream:
                stream.write(ww.pilot.json_bytes(identity))
        require(json.loads(regular(target).read_bytes()) == identity, "published pin conflict")
        print("Verified installed RC4", target, identity)


def baseline(parent):
    root = directory(parent, "baseline")
    # Preserve 0.8.0 reproducibility after the verified RC2 moves into baseline.
    if json.loads(regular(child(root, "manifest.json")).read_bytes()).get("version") == "0.8.0":
        root = directory(inputs(parent), "baseline071")
    payload, identity = released(root)
    require(json.loads(regular(child(inputs(parent), PIN)).read_bytes()) == identity,
            "published RC4 pin mismatch")
    return payload, identity["sha256"]


def module(data, archive, tar, *, fields=None):
    """Reproduce the reviewed three-table archive from official and translation inputs."""
    files = audit.index_data(data)
    require(file_sha(archive) == ww.pilot.ARCHIVE_SHA, "unexpected translation archive")
    master = files[OWNER.casefold()].read_bytes()
    require(audit.dependencies(master, OWNER) == [audit.BASE], "unexpected DLC dependencies")
    en, origins = audit.english_tables(files, OWNER)
    uk = audit.translated_tables(archive, tar, OWNER)
    english, ukrainian = parse_tables(en), parse_tables(uk)
    require({k: len(v) for k, v in english.items()} == COUNTS and
            {k: (sha(uk[k]), len(v)) for k, v in ukrainian.items()} == phase43.inventory(OWNER),
            "unexpected Contraptions tables")
    require(all(v.keys() == ukrainian[k].keys() for k, v in english.items()), "StringID mismatch")
    source = ww.pilot.index_records(master, (audit.BASE, OWNER))
    _, records, missing, bad = ww.pilot.classify(master, source, english, ukrainian, set(), owner=OWNER)
    require(not bad and len(missing) == 5, "unexpected translation scope")
    held = set()
    for record in records:
        if record["signature"] == "CELL":
            for field in record["fields"]:
                kind, sid = field["table"], int(field["id"], 16)
                if sid and field["tag"] == "FULL" and len(ukrainian[kind][sid]) > 33 and (
                        ukrainian[kind][sid] != english[kind][sid]):
                    held.add((kind, sid))
    tables, rows = phase43.ww.archive_tables(english, ukrainian, missing, bad, set(), ck_held=held)
    check_dlc(master, english, tables)
    counts = Counter(row["delivery"] for row in rows)
    require(counts == {"archive_only_candidate": 1340, "unchanged": 40, "held_unmapped": 5,
                       "held_ck_cell": 2}, "unexpected translation scope")
    blob = phase43.ww.pack_tables(files, origins, en, tables, owner=OWNER)
    require(sha(blob) == MODULE_SHA, "reviewed Contraptions archive mismatch")
    if fields is not None:
        delivery = {(r["table"], r["id"]): r["delivery"] for r in rows}
        for r in json.loads(ww.review(master, english, tables, {}, masters=(audit.BASE, OWNER))):
            del r["changed"]
            r["delivery"] = delivery[r["kind"], r["id"]]
            fields.append(r)
    return blob, dict(master_sha256=sha(master), counts=dict(counts), inventory=rows)


def corrected(blob, rows, raw):
    """Check every selected row against the reproduced RC1, then verify exact table deltas."""
    items = json.loads(raw.decode("utf-8-sig"))
    require(isinstance(items, list) and items, "empty corrections")
    lookup = {(r["kind"], r["id"]): r for r in rows}
    tables = phase4321.tables(blob, OWNER)
    delta = []
    for item in items:
        require(isinstance(item, dict) and set(item) == {
            "kind", "id", "bindings", "original", "before", "after", "delivery", "reason"}
            and all(isinstance(item[k], str) for k in item if k != "bindings"),
            "invalid correction schema")
        kind, key = item["kind"], item["id"]
        row = lookup.pop((kind, key), None)
        require(row and row["delivery"] == "archive_only_candidate"
                and all(item[k] == row[k] for k in row if k != "after"),
                "stale, duplicate or held correction")
        require(row["bindings"] and all(ref.startswith(OWNER + ":") and " CELL." not in ref
                                        for ref in row["bindings"]), "unsafe binding")
        new = item["after"]
        require(item["reason"].strip() and new.strip() and new not in (row["before"], row["original"])
                and re.search("[А-Яа-яІіЇїЄєҐґ]", new)
                and not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", new), "invalid Ukrainian text")
        ww.table_syntax.check_field(row["original"], new)
        sid = int(key, 16)
        old = tables[kind][sid]
        require(old == row["before"].encode(), "RC1 text drift")
        tables[kind][sid] = new.encode()
        delta.append(dict(kind=kind, id=key, before=sha(old), after=sha(new.encode())))
    directory_rows, members = ua.decode(blob)
    for path, kind in audit.table_names(OWNER).items():
        if any(d["kind"] == kind for d in delta):
            members[path] = ww.base_assets.encode_table(kind, tables[kind])
    result = ww.base_assets.pack(io.BytesIO(blob), list(enumerate(directory_rows)), members)
    require(phase4321.tables(result, OWNER) == tables and ua.decode(result)[1] == members,
            "RC2 table readback mismatch")
    return result, dict(corrections_sha256=sha(raw), changes=delta, delivered_module_sha256=sha(result))


def products(parent, data, archive, tar, archive2, *, corrections=None):
    previous, hashes = baseline(parent)
    fields = [] if corrections is not None else None
    addon, review = module(data, archive, tar, fields=fields)
    require(sha(addon) == MODULE_SHA, "wrong module")
    if corrections is not None:
        addon, delta = corrected(addon, fields, corrections)
        review.update(delta)
    added = ua.decode(addon)[1]
    require({k: len(v) for k, v in phase4321.tables(addon, OWNER).items()} == COUNTS,
            "wrong Contraptions table sizes")
    payload = {pkg.PLUGIN: previous[pkg.PLUGIN]}
    for name in (pkg.ARCHIVE, pkg.PLAYSTATION_ARCHIVE):
        payload[name] = ua.combine(previous[name], [(OWNER, addon, sum(COUNTS.values()))])
    require(archive2.is_absolute() and archive2.name.lower() == "archive2.exe", "expected Archive2.exe")
    payload[pkg.XBOX_ARCHIVE] = pkg.build_xbox_archive(payload[pkg.ARCHIVE], regular(archive2))
    for name in current.ALL - {pkg.PLUGIN}:
        old = ua.decode(previous[name])[1]
        require(not old.keys() & added.keys() and ua.decode(payload[name])[1] == {**old, **added},
                "unexpected platform delta: " + name)
    files = {ww.DATA+n: v for n, v in payload.items()}
    files[ZIP] = pkg.mod_manager_zip(payload)
    with zipfile.ZipFile(io.BytesIO(files[ZIP])) as z:
        require(z.namelist() == list(pkg.NAMES["pc"]) and all(z.read(n) == payload[n] for n in z.namelist()),
                "PC ZIP mismatch")
    report = dict(case=ww.LABEL, private=True, version="0.8.0", revision="RC2" if corrections is not None else "RC1",
                  creation=ua.CREATION,
                  source_sha256=hashes, module_sha256=MODULE_SHA, owner=OWNER, tables=COUNTS,
                  masters=[audit.BASE], sha256={k: sha(v) for k, v in files.items()}, **review)
    files["manifest.json"] = ww.pilot.json_bytes(report)
    files["SHA256SUMS"] = "".join(f"{sha(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


LOCK_NAME = "contraptions080.lock.json"
EDIT_NAME = "contraptions-rc2.json"
EDIT_COUNT = 79


def identity(files):
    report = json.loads(files["manifest.json"])
    require(report["revision"] == "RC2" and len(report["changes"]) == EDIT_COUNT,
            "expected 79 validated RC2 corrections")
    return ww.pilot.json_bytes(dict(version="0.8.0", revision="RC2", count=EDIT_COUNT,
                                    corrections_sha256=report["corrections_sha256"],
                                    module_sha256=report["delivered_module_sha256"],
                                    files={name: sha(blob) for name, blob in files.items()}))


def check_installed(parent, data, files):
    build = parent.parent
    phase4326.verify(directory(parent, ww.LABEL), files)
    meta, active = current.read_current(directory(build, "current"))
    report = json.loads(files["manifest.json"])
    expected = {name: files[ww.DATA + name] for name in current.ALL}
    require(meta["package"] == ww.LABEL and meta["previous"] == report["source_sha256"]
            and active == expected, "current differs from RC2")
    receipt = regular(child(directory(build, "profile-state"), "ck-installed.json"))
    require(json.loads(receipt.read_bytes()) == dict(destination=str(data.resolve()), sha256=meta["sha256"]),
            "RC2 receipt mismatch")
    for name, blob in expected.items():
        require(regular(child(data, name)).read_bytes() == blob, "installed RC2 differs: " + name)


def keep(path, value):
    """Existing private inputs and public fingerprints are never overwritten."""
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(value)
    require(regular(path).read_bytes() == value, "existing RC2 pin differs")


def locked_input(parent, fingerprint):
    digest = json.loads(fingerprint)["corrections_sha256"]
    require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest), "bad RC2 pin")
    raw = regular(child(inputs(parent), digest + ".json")).read_bytes()
    require(sha(raw) == digest, "pinned RC2 edits changed")
    return raw


def reproduce(parent, args, exe, target):
    freeze = args.action == "freeze"
    state = directory(parent.parent, "profile-state")
    with lock(state):
        require(not child(state, "pending.json").exists(), "pending transaction")
        existing = regular(target).read_text(encoding="ascii").encode() if target.exists() else None
        require(freeze or existing, "freeze the installed RC2 first")
        source = child(inputs(parent), EDIT_NAME)
        raw = regular(source).read_bytes() if freeze else locked_input(parent, existing)
        first = products(parent, args.data, args.archive, args.tar, exe, corrections=raw)
        fingerprint = identity(first)
        require(not target.exists() or existing == fingerprint, "RC2 lock mismatch")
        if freeze:
            check_installed(parent, args.data, first)
        # Reload all inputs and invoke Archive2 again in a new temporary directory.
        again = regular(source).read_bytes() if freeze else locked_input(parent, existing)
        second = products(parent, args.data, args.archive, args.tar, exe, corrections=again)
        require(first == second and raw == again, "independent RC2 builds differ")
        if freeze:
            check_installed(parent, args.data, second)
            keep(child(inputs(parent), sha(raw) + ".json"), raw)
            if existing is None:
                keep(target, fingerprint)
        require(regular(target).read_text(encoding="ascii").encode() == fingerprint
                and locked_input(parent, fingerprint) == raw, "RC2 lock readback failed")
        print("Two independent builds match. RC2 lock verified.")
        print(fingerprint.decode("ascii"), end="")


def run(args):
    build = directory(pkg.ROOT, "build")
    parent = directory(build, "artifacts")
    edits = getattr(args, "corrections", None)
    require(edits is None or args.action in ("build", "verify", "check"), "unexpected corrections")
    if args.action in ("export", "check"):
        fields = []
        blob, _ = module(args.data, args.archive, args.tar, fields=fields)
        if args.action == "check":
            require(edits is not None, "check requires --corrections")
            _, result = corrected(blob, fields, regular(edits).read_bytes())
        else:
            result = fields
        print(ww.pilot.json_bytes(result).decode("ascii"))
        return
    if args.action == "pin":
        return pin(parent, args.data)
    if args.action == "review":
        print(ww.pilot.json_bytes(module(args.data, args.archive, args.tar)[1]).decode("ascii"))
        return
    exe = args.archive2 or args.data.parent / "Tools/Archive2/Archive2.exe"
    target = child(directory(pkg.ROOT, "reports"), LOCK_NAME)
    if args.action in ("freeze", "reproduce"):
        return reproduce(parent, args, exe, target)
    raw = regular(edits).read_bytes() if edits is not None else None
    fingerprint = None
    if target.exists():
        fingerprint = regular(target).read_text(encoding="ascii").encode()
        pinned = locked_input(parent, fingerprint)
        require(raw is None or raw == pinned, "different corrections supplied for locked RC2")
        raw = pinned
    files = products(parent, args.data, args.archive, args.tar, exe, corrections=raw)
    if fingerprint is not None:
        require(identity(files) == fingerprint, "RC2 lock mismatch")
    ps4_diagnostics.finish_control(parent, child(parent, ww.LABEL), files, args.action)
    meta, active = current.read_current(directory(build, "current"))
    require(meta["package"] == ww.LABEL and meta["previous"] == json.loads(files["manifest.json"])["source_sha256"]
            and active == {n: files[ww.DATA+n] for n in current.ALL}, "current differs from 0.8.0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("freeze", "reproduce", "pin", "review", "export", "check", "build", "verify"))
    parser.add_argument("--data", type=Path, default=Path(os.environ.get("F4UA_DATA", pkg.DEFAULT_DATA)))
    parser.add_argument("--archive", type=Path, default=Path(os.environ.get("F4UA_ARCHIVE", pkg.ROOT.parent / "F4UA.7z")))
    parser.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"))
    parser.add_argument("--archive2", type=Path)
    parser.add_argument("--corrections", type=Path, help="private reviewed JSON for RC2")
    try:
        run(parser.parse_args())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"0.8.0 stopped: {exc}\n")
