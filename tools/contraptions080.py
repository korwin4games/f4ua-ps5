"""Private 0.8.0 candidate. Extend the installed 0.7.1 RC4 without a DLC plugin."""
import argparse
from collections import Counter
import io
import json
import os
from pathlib import Path
import subprocess
import zipfile

from tools import current_package as current, phase43, phase432, phase4321, phase54 as pkg
from tools import phase4_audit as audit, ps4_diagnostics, unified_archive as ua, workshop071 as ww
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
    payload, identity = released(directory(parent, "baseline"))
    require(json.loads(regular(child(inputs(parent), PIN)).read_bytes()) == identity,
            "published RC4 pin mismatch")
    return payload, identity["sha256"]


def module(data, archive, tar):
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
    counts = Counter(row["delivery"] for row in rows)
    require(counts == {"archive_only_candidate": 1340, "unchanged": 40, "held_unmapped": 5,
                       "held_ck_cell": 2}, "unexpected translation scope")
    blob = phase43.ww.pack_tables(files, origins, en, tables, owner=OWNER)
    require(sha(blob) == MODULE_SHA, "reviewed Contraptions archive mismatch")
    return blob, dict(master_sha256=sha(master), counts=dict(counts), inventory=rows)


def products(parent, data, archive, tar, archive2):
    previous, hashes = baseline(parent)
    addon, review = module(data, archive, tar)
    require(sha(addon) == MODULE_SHA, "wrong module")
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
    report = dict(case=ww.LABEL, private=True, version="0.8.0", revision="RC1", creation=ua.CREATION,
                  source_sha256=hashes, module_sha256=MODULE_SHA, owner=OWNER, tables=COUNTS,
                  masters=[audit.BASE], sha256={k: sha(v) for k, v in files.items()}, **review)
    files["manifest.json"] = ww.pilot.json_bytes(report)
    files["SHA256SUMS"] = "".join(f"{sha(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


def run(args):
    build = directory(pkg.ROOT, "build")
    parent = directory(build, "artifacts")
    if args.action == "pin":
        return pin(parent, args.data)
    if args.action == "review":
        print(ww.pilot.json_bytes(module(args.data, args.archive, args.tar)[1]).decode("ascii"))
        return
    exe = args.archive2 or args.data.parent / "Tools/Archive2/Archive2.exe"
    files = products(parent, args.data, args.archive, args.tar, exe)
    ps4_diagnostics.finish_control(parent, child(parent, ww.LABEL), files, args.action)
    meta, active = current.read_current(directory(build, "current"))
    require(meta["package"] == ww.LABEL and meta["previous"] == json.loads(files["manifest.json"])["source_sha256"]
            and active == {n: files[ww.DATA+n] for n in current.ALL}, "current differs from 0.8.0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("pin", "review", "build", "verify"))
    parser.add_argument("--data", type=Path, default=Path(os.environ.get("F4UA_DATA", pkg.DEFAULT_DATA)))
    parser.add_argument("--archive", type=Path, default=Path(os.environ.get("F4UA_ARCHIVE", pkg.ROOT.parent / "F4UA.7z")))
    parser.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"))
    parser.add_argument("--archive2", type=Path)
    try:
        run(parser.parse_args())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"0.8.0 stopped: {exc}\n")
