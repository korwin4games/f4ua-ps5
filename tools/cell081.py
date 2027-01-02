"""Private 0.8.1 CELL review. The only writable game member is Fallout4_en.strings."""
import argparse
import csv
import io
import json
import mmap
import os
from pathlib import Path
import re
import unicodedata
import zipfile

from tools import base_assets as assets, base_records as br, ck_warnings, contraptions080 as cw
from tools import phase12, phase511, table_syntax
from tools.contraptions080 import current, pkg, ua, ww
from tools.phase12_inputs import ba2_directory, file_sha, parse_tables, sha
from tools.run_profile import child, directory, regular, require

PATH = b"strings/fallout4_en.strings"
ZIP = "pc/F4UA-0.8.1.zip"


def targets():
    with (pkg.ROOT / "reports/phase511-cell-decisions.csv").open(encoding="utf-8-sig") as stream:
        rows = [r for r in csv.DictReader(stream) if int(r["bytes_after"]) > ck_warnings.LIMIT]
    require(len(rows) == len({r["form_id"] for r in rows}) ==
            len({r["string_id"] for r in rows}) == 24, "historical CELL inventory drift")
    return {r["form_id"]: r for r in rows}


def source(parent, slot="baseline"):
    root = directory(parent, slot)
    pin = json.loads((pkg.ROOT / "reports" / cw.LOCK_NAME).read_bytes())
    require(pin["count"] == 79 and pin["version"] == "0.8.0" and pin["revision"] == "RC2",
            "expected locked 0.8.0")
    require(set(pin["files"]) == {ww.DATA+n for n in current.ALL} |
            {cw.ZIP, "manifest.json", "SHA256SUMS"}, "incomplete release lock")
    for key, digest in pin["files"].items():
        path = root
        for part in key.split("/"):
            require(part and part not in (".", "..") and not any(c in part for c in "\\:"), "bad lock path")
            path = child(path, part)
        require(file_sha(regular(path)) == digest, f"0.8.0 drift: {key}")
    data = directory(directory(root, "ck"), "Data")
    require({p.name for p in data.iterdir()} == current.ALL, "unexpected source files")
    payload = {n: regular(child(data, n)).read_bytes() for n in current.ALL}
    hashes = {n: sha(v) for n, v in payload.items()}
    require(all(pin["files"][ww.DATA+n] == v for n, v in hashes.items()), "wrong CK payload")
    ua.verify_base(payload[pkg.PLUGIN])
    return payload, hashes


def strings(blob):
    return parse_tables({".strings": blob})[".strings"]


def bindings(master, english, prior, expected):
    wanted = {int(r["string_id"], 16) for r in expected.values()}
    refs = {key: [] for key in wanted}
    names = {}
    for _, sig, detail, start, stop in br.records(master, 0, len(master)):
        if sig not in br.SCHEMA or int.from_bytes(detail[:4], "little") & 0x20:
            continue
        raw = br.payload(master, detail, start, stop)
        form = f"{ww.pilot.form_id(detail):08X}"
        for tag, _, _, _, kind, sid in br.localized(sig, raw):
            if kind != ".strings" or not sid:
                continue
            if sig == b"CELL" and tag == b"FULL":
                names[form] = phase511.stock_text(prior[sid])
            if sid in wanted:
                refs[sid].append(f"{form} {sig.decode()}.{tag.decode()}")
    rows = []
    for form, r in expected.items():
        key = int(r["string_id"], 16)
        require(f"{form} CELL.FULL" in refs[key] and len(prior[key]) == int(r["bytes_after"]),
                "unexpected CELL binding or length " + form)
        before = prior[key].decode()
        rows.append(dict(form=form, id=r["string_id"], bindings=refs[key], before=before,
                         original=phase511.stock_text(english[key]), history=r["reason"],
                         after=before, reason=""))
    return rows, names


def review(data, payload):
    master = child(data, "Fallout4.esm")
    require(file_sha(master) == phase12.MASTER_SHA, "unexpected Fallout4.esm")
    with child(data, "Fallout4 - Interface.ba2").open("rb") as stream:
        entry, = [e for e in ba2_directory(stream) if e[0] == PATH]
        original = assets.extract(stream, entry)
    require(sha(original) == phase12.ENGLISH_SHA[".strings"], "unexpected English STRINGS")
    prior = strings(ua.decode(payload[pkg.ARCHIVE])[1][PATH])
    with master.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as view:
        rows, names = bindings(view, strings(original), prior, targets())
    return prior, rows, names


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def decide(raw, rows, names):
    items = json.loads(raw.decode("utf-8-sig"))
    pending = {r["form"]: r for r in rows}
    require(isinstance(items, list) and len(items) == len(pending), "review every CELL")
    reserved = {normalize(v) for v in names.values()}
    decisions, edits = [], {}
    for item in items:
        require(isinstance(item, dict) and isinstance(item.get("form"), str), "bad decision")
        row = pending.pop(item["form"], None)
        require(row and item.keys() == row.keys() and all(item[k] == row[k] for k in row
                if k not in ("after", "reason")), "stale or duplicate decision")
        new = item["after"]
        require(isinstance(new, str) and isinstance(item["reason"], str) and item["reason"].strip(),
                "missing decision or rationale")
        changed = new != row["before"]
        if changed:
            require(row["bindings"] == [row["form"] + " CELL.FULL"], "shared StringID")
            require(new == new.strip() and re.search("[А-Яа-яІіЇїЄєҐґ]", new)
                    and all(c.isprintable() for c in new) and len(new.encode()) <= ck_warnings.LIMIT,
                    "expected printable Ukrainian within 33 bytes")
            require(normalize(new) not in reserved, "duplicate CELL name")
            table_syntax.check_field(row["original"], new)
            reserved.add(normalize(new))
            edits[int(row["id"], 16)] = new.encode()
        decisions.append(dict(form=row["form"], id=row["id"], changed=changed,
                              size=len(new.encode()), value_sha256=sha(new.encode())))
    require(not pending and edits, "no safe edits")
    return edits, decisions


def patch(blob, prior, edits):
    rows, members = ua.decode(blob)
    require(strings(members[PATH]) == prior and edits.keys() <= prior.keys(), "base table drift")
    values = {**prior, **edits}
    members[PATH] = assets.encode_table(".strings", values)
    result = assets.pack(io.BytesIO(blob), list(enumerate(rows)), members)
    actual = ua.decode(result)[1]
    require(actual == members and strings(actual[PATH]) == values, "unexpected BA2 changes")
    return result


def package(payload, hashes, prior, edits, decisions, raw, exe):
    result = {pkg.PLUGIN: payload[pkg.PLUGIN]}
    for name in (pkg.ARCHIVE, pkg.PLAYSTATION_ARCHIVE):
        result[name] = patch(payload[name], prior, edits)
    require(exe.is_absolute() and exe.name.lower() == "archive2.exe", "expected Archive2.exe")
    require(ua.decode(payload[pkg.XBOX_ARCHIVE])[1] == ua.decode(payload[pkg.ARCHIVE])[1], "Xbox source drift")
    result[pkg.XBOX_ARCHIVE] = pkg.build_xbox_archive(result[pkg.ARCHIVE], regular(exe))
    require(ua.decode(result[pkg.XBOX_ARCHIVE])[1] == ua.decode(result[pkg.ARCHIVE])[1], "Xbox drift")
    files = {ww.DATA+n: v for n, v in result.items()}
    files[ZIP] = pkg.mod_manager_zip(result)
    with zipfile.ZipFile(io.BytesIO(files[ZIP])) as z:
        require(z.namelist() == list(pkg.NAMES["pc"]) and all(z.read(n) == result[n] for n in z.namelist()),
                "PC ZIP drift")
    files["manifest.json"] = ww.pilot.json_bytes(dict(case=ww.LABEL, private=True, version="0.8.1",
        revision="RC1", creation=ua.CREATION, source_sha256=hashes, decisions=decisions,
        review_sha256=sha(raw), sha256={n: sha(v) for n, v in files.items()}))
    files["SHA256SUMS"] = "".join(f"{sha(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


def run(args):
    build = directory(pkg.ROOT, "build")
    parent = directory(build, "artifacts")
    if args.action == "preflight":
        payload, _ = source(parent, ww.LABEL)
        cw.check_installed(parent, args.data, {**{ww.DATA+n: v for n, v in payload.items()},
            **{k: (parent / ww.LABEL / k).read_bytes() for k in ("manifest.json", "SHA256SUMS", cw.ZIP)}})
        print("Published 0.8.0 candidate, current and installation match")
        return
    payload, hashes = source(parent, ww.LABEL if args.action == "review-published" else "baseline")
    prior, rows, names = review(args.data, payload)
    if args.action in ("review", "review-published"):
        print(ww.pilot.json_bytes(rows).decode())
        return
    raw = regular(child(cw.inputs(parent), "cell081.json")).read_bytes()
    edits, decisions = decide(raw, rows, names)
    if args.action == "check":
        print(ww.pilot.json_bytes(decisions).decode())
        return
    exe = args.archive2 or args.data.parent / "Tools/Archive2/Archive2.exe"
    files = package(payload, hashes, prior, edits, decisions, raw, exe)
    cw.ps4_diagnostics.finish_control(parent, child(parent, ww.LABEL), files, args.action)
    meta, active = current.read_current(directory(build, "current"))
    require(meta["package"] == ww.LABEL and meta["previous"] == hashes and
            active == {n: files[ww.DATA+n] for n in current.ALL}, "current differs from RC1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("preflight", "review-published", "review", "check", "build", "verify"))
    parser.add_argument("--data", type=Path, default=Path(os.environ.get("F4UA_DATA", pkg.DEFAULT_DATA)))
    parser.add_argument("--archive2", type=Path)
    run(parser.parse_args())
