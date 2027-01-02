"""Phase 4.2.2–4.2.3: private, profile-bound compatibility and table probes.

Never install into Data; never publish. A table candidate is not evidence of
runtime delivery. All input authentication is inherited from Phase 4.2.
"""
import argparse
from collections import Counter
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zlib

from tools.ck_warnings import check_dlc
from tools import base_assets as assets, base_records as br, phase42 as pilot
from tools import phase4_audit as audit
from tools.phase12_inputs import ba2_directory, file_sha, parse_tables, sha
from tools.phase12_records import inline_header

BASE_ESP = "F4UABase.esp"
COMPAT = "F4UAWastelandCompat.esp"
ARCHIVE = "F4UAWastelandPilot - Main.ba2"
PILOT_SHA = "88bb753a10fa6b560564b71a52f827155a42af0bf740a1f8ee5426f026852c6e"
REVIEWED = {0x245AA7: b"CONT", 0x245AA8: b"CONT",
            0x249E4B: b"FLST", 0x249E4C: b"FLST"}
CHANGED_TAGS = {b"CONT": {"KSIZ", "KWDA", "PTRN"}, b"FLST": {"LNAM"}}
# CK 1.11.246.0: d07e928's archive caused three InitItem failures.
# File-relative object IDs in DLCworkshop01.esm, not global load order IDs.
# Do not apply the base game's CELL length rules to unrelated DLC fields.
CK_CELL_HOLDS = {0x000BE3: 0x1F2, 0x00091F: 0xF3, 0x000C10: 0xB9}


def validate_profile(profile, installed, *, owner=pilot.OWNER):
    """Require an observed, isolated, full official + base active order."""
    names = {n.casefold(): n for n in (audit.BASE, owner, *installed, BASE_ESP)}
    if not isinstance(profile, list) or any(not isinstance(p, str) for p in profile):
        raise ValueError("profile must be an ordered JSON array of active plugin names")
    if len(profile) != len(names) or set(p.casefold() for p in profile) != names.keys():
        raise ValueError("profile must contain exactly installed official masters and F4UABase.esp")
    order = [names[n.casefold()] for n in profile]
    if order[0] != audit.BASE or order[-1] != BASE_ESP:
        raise ValueError("profile requires Fallout4.esm first and F4UABase.esp last")
    for owner, metadata in installed.items():
        if any(order.index(dep) >= order.index(owner) for dep in metadata["masters"]):
            raise ValueError("profile dependency order invalid")
    return order


def compatibility(order, master, base, esp, source, base_refs, base_mod, overlaps, ukrainian):
    selected, rows = {}, []
    for key, rec in source.items():
        if key not in base_mod:
            continue
        if key[0] != audit.BASE or REVIEWED.get(key[1]) != rec[1]:
            raise ValueError("unexpected compatibility identity")
        path, sig, detail, *_ = rec
        stock, mod = base_refs[key], base_mod[key]
        raw, a, b = (pilot.payload(data, record) for data, record in
                     ((master, rec), (base, stock), (esp, mod)))
        existing = set(overlaps[key]) | {pilot.OWNER}
        stock_winner = max(existing - {BASE_ESP}, key=order.index)
        reasons = []
        if existing != {pilot.OWNER, BASE_ESP}:
            reasons.append("other_official_override")
        if len(path) != 1 or path[0][:8] != sig + bytes(4):
            reasons.append("not_direct_top_group")
        if any(r[1] != sig or int.from_bytes(r[2][:4], "little") & 0x20 for r in (rec, stock, mod)):
            reasons.append("signature_or_deleted")
        if any(tag == b"VMAD" for data in (raw, a, b) for tag, *_ in br.fields(data)):
            reasons.append("vmad")
        stock_fields = pilot.nontext_fields(a, sig)
        mod_fields = pilot.nontext_fields(b, sig)
        dlc_fields = pilot.nontext_fields(raw, sig)
        if stock_fields != mod_fields or inline_header(stock[2])[:4] != inline_header(mod[2])[:4]:
            reasons.append("base_nontext_or_flags_changed")
        if inline_header(rec[2])[:4] != inline_header(mod[2])[:4]:
            reasons.append("dlc_flags_changed")
        diffs = pilot.difference_tags(mod_fields, dlc_fields)
        stable = lambda fields: [(tag, value) for tag, value in fields if tag.decode() not in CHANGED_TAGS[sig]]
        if set(diffs["tags"]) - CHANGED_TAGS[sig] or stable(mod_fields) != stable(dlc_fields):
            reasons.append("unreviewed_dlc_nontext_difference")
        target = pilot.resolved_full(raw, sig, ukrainian)
        if len(target) != 1 or not target[0] or pilot.inline_full(b) != target:
            reasons.append("localized_full_disagrees")
        if not reasons:
            selected[key] = rec
        rows.append({"object_id": f"{key[1]:06X}", "signature": sig.decode(),
                     "stock_winner": stock_winner, "current_winner": max(existing, key=order.index),
                     "delivery": "compat_candidate" if not reasons else "held",
                     "reasons": reasons, "dlc_nontext_differences": diffs})
    if set(base_mod) != {(audit.BASE, form) for form in REVIEWED}:
        raise ValueError("compatibility scope changed")
    return selected, rows


def verify_ck_cell_holds(review, english, ukrainian):
    """Bind each CK fallback to one changed, held DLC-owned CELL.FULL slot.

    The authenticated Phase 4.2 review includes every recognized reference to
    a changed ID, including references in non-pilot records. Refuse to apply
    an ID-level fallback if it would also change another recognized field.
    """
    if len(set(CK_CELL_HOLDS.values())) != len(CK_CELL_HOLDS):
        raise ValueError("duplicate CK CELL fallback ID")
    expected = {(".strings", sid): form for form, sid in CK_CELL_HOLDS.items()}
    hits = {pair: [] for pair in expected}
    for row in review:
        for field in row["fields"]:
            pair = field["table"], int(field["id"], 16)
            if pair in hits:
                hits[pair].append((row, field))
    rows = []
    for pair, form in sorted(expected.items()):
        kind, sid = pair
        if len(hits[pair]) != 1:
            raise ValueError(f"CK CELL fallback missing or shared binding: {sid:08X}")
        row, field = hits[pair][0]
        if (pilot.form_key(int(row["form"], 16), pilot.MASTERS) != (pilot.OWNER, form)
                or row["signature"] != "CELL" or row["delivery"] != "held"
                or field["tag"] != "FULL" or field["occurrence"] != 0):
            raise ValueError(f"CK CELL fallback identity mismatch: {sid:08X}")
        en, ua = english[kind][sid], ukrainian[kind][sid]
        if en == ua:
            raise ValueError(f"unexpected unchanged CK CELL fallback: {sid:08X}")
        rows.append({"form_owner": pilot.OWNER, "object_id": f"{form:06X}", "form": row["form"],
                     "signature": "CELL", "field": "FULL", "table": kind, "id": f"{sid:08X}",
                     "english_bytes": len(en), "ukrainian_bytes": len(ua),
                     "delivery": "held_ck_cell", "reason": "ck_inititem_regression",
                     "evidence": {"commit": "d07e928", "ck_version": "1.11.246.0"}})
    return rows


def archive_tables(english, ukrainian, unmapped, bad, inline, *, ck_held=frozenset()):
    # Preserve exact table ownership and all English fallback keys.
    if (english.keys() != ukrainian.keys()
            or set(english) != set(audit.table_names(pilot.OWNER).values())
            or any(english[k].keys() != ukrainian[k].keys() for k in english)):
        raise ValueError("archive table key mismatch")
    # A CELL fallback must be disjoint from the pre-existing fallback and
    # inline sets; the ESPs must stay byte-identical.
    if (set(ck_held) & (set(unmapped) | set(bad) | set(inline))
            or any(kind != ".strings" or sid not in english[kind]
                   or english[kind][sid] == ukrainian[kind][sid] for kind, sid in ck_held)):
        raise ValueError("unexpected CK CELL fallback table scope")
    merged, rows = {}, []
    for kind in sorted(english):
        merged[kind] = {}
        for sid, original in english[kind].items():
            pair = kind, sid
            target = ukrainian[kind][sid]
            if pair in ck_held:
                delivery = "held_ck_cell"
            elif pair in unmapped:
                delivery = "held_unmapped"
            elif pair in bad:
                delivery = "held_format"
            elif target == original:
                delivery = "unchanged"
            else:
                delivery = "inline_and_archive" if pair in inline else "archive_only_candidate"
            merged[kind][sid] = target if delivery in ("inline_and_archive", "archive_only_candidate") else original
            rows.append({"table": kind, "id": f"{sid:08X}", "delivery": delivery,
                         "source_differs": target != original})
    return merged, rows


def pack_tables(files, origins, raw_en, merged, *, owner=pilot.OWNER):
    names = {name: assets.encode_table(kind, merged[kind])
             for name, kind in audit.table_names(owner).items()}
    headers = []
    for name, kind in sorted(audit.table_names(owner).items()):
        with files[origins[kind].casefold()].open("rb") as stream:
            found = [(i, row) for i, row in enumerate(ba2_directory(stream)) if row[0] == name]
            if len(found) != 1 or assets.extract(stream, found[0][1]) != raw_en[kind]:
                raise ValueError("English archive member changed")
            headers.extend(assets.directory_headers(stream, found))
    blob = assets.pack(io.BytesIO(), [], names, extra_headers=headers)
    stream = io.BytesIO(blob)
    rows = list(ba2_directory(stream))
    if len(rows) != len(names) or {r[0] for r in rows} != names.keys():
        raise ValueError("unexpected BA2 membership")
    decoded = {audit.table_names(owner)[r[0]]: assets.extract(stream, r) for r in rows}
    if parse_tables(decoded) != merged:
        raise ValueError("archive table readback differs")
    return blob


def prepare(data, archive, tar, audit_path, base_esp, profile, *, approved_plan=None):
    def extension(parent, *, files, master, base, esp, source, selected, english,
                  ukrainian, base_refs, base_mod, overlaps, raw_en):
        order = validate_profile(profile, parent["other_installed_official_masters"])
        compat, conflicts = compatibility(order, master, base, esp, source, base_refs,
                                           base_mod, overlaps, ukrainian)
        pilot_bytes, pilot_report = pilot.build_plugin(master, selected, ukrainian)
        if sha(pilot_bytes) != PILOT_SHA:
            raise ValueError("published pilot reference hash changed")
        inline = {(kind, sid) for rec in selected.values()
                  for _, _, _, _, kind, sid in br.localized(rec[1], pilot.payload(master, rec)) if sid}
        ck_cells = verify_ck_cell_holds(parent["record_review"], english, ukrainian)
        ck_held = {(row["table"], int(row["id"], 16)) for row in ck_cells}
        # A compatibility record must not carry a held CK table slot either.
        compat_slots = {(kind, sid) for rec in compat.values()
                        for _, _, _, _, kind, sid in br.localized(rec[1], pilot.payload(master, rec)) if sid}
        if ck_held & compat_slots:
            raise ValueError("CK CELL fallback intersects compatibility record")
        merged, rows = archive_tables(english, ukrainian, pilot.UNMAPPED,
                                      pilot.format_issues(english, ukrainian), inline,
                                      ck_held=ck_held)
        check_dlc(master, english, merged)
        artifacts = {pilot.PILOT: pilot_bytes,
                     ARCHIVE: pack_tables(files, parent["english_archive"], raw_en, merged)}
        reports = {pilot.PILOT: pilot_report}
        if compat:
            artifacts[COMPAT], reports[COMPAT] = pilot.build_plugin(
                master, compat, ukrainian, allowed_owners=(audit.BASE,))
        by_id = {(r["table"], r["id"]): r["delivery"] for r in rows}
        held = [{**r, "fields": [{**f, "table_candidate": by_id.get((f["table"], f["id"]), "empty_slot")}
                                  for f in r["fields"]]}
                for r in parent["record_review"] if r["delivery"] == "held"]
        plan = {"status": "private_pc_experiment_runtime_unverified", "parent_plan_sha256": parent["plan_sha256"],
                "input_hashes": parent["input_hashes"], "other_installed_official_masters": parent["other_installed_official_masters"],
                "observed_profile": order, "required_candidate_order": [*order, pilot.PILOT] + ([COMPAT] if compat else []),
                "compatibility": conflicts, "held_record_review": held,
                "unmapped": parent["unmapped"], "cue_review": parent["cue_review"], "ck_cell_holds": ck_cells,
                "table_review": rows, "table_counts": dict(Counter(r["delivery"] for r in rows)),
                "readback": reports, "artifact_sha256": {name: sha(blob) for name, blob in artifacts.items()}}
        digest = sha(pilot.json_bytes(plan))
        plan["plan_sha256"] = digest
        if approved_plan is not None and approved_plan != digest:
            raise ValueError("plan hash mismatch; review a fresh plan")
        return plan, artifacts if approved_plan is not None else None
    return pilot.prepare(data, archive, tar, audit_path, base_esp, extension=extension)


def save_candidate(plan, artifacts, run):
    if set(artifacts) not in ({pilot.PILOT, ARCHIVE}, {pilot.PILOT, ARCHIVE, COMPAT}):
        raise ValueError("unexpected artifact set")
    return save_private(plan, artifacts, run, "continuation")


def save_private(plan, artifacts, run, prefix):
    if not all(re.fullmatch(r"[A-Za-z0-9_-]+", part) for part in (prefix, run)):
        raise ValueError("invalid run name")
    root = pilot.ROOT / "build/phase4"
    if root.resolve() != root.absolute():
        raise ValueError("unsafe build directory symlink")
    root.mkdir(parents=True, exist_ok=True)
    destination = root / (prefix + "-" + run)
    if destination.exists() or destination.is_symlink():
        raise ValueError("continuation output already exists")
    tmp = Path(tempfile.mkdtemp(prefix=".continuation-", dir=root))
    try:
        if any(not re.fullmatch(r"[A-Za-z0-9_ -]+[.](esp|ba2)", name) for name in artifacts):
            raise ValueError("unexpected artifact path")
        if artifacts.keys() != plan["artifact_sha256"].keys():
            raise ValueError("artifact manifest mismatch")
        for name, blob in artifacts.items():
            path = tmp / name
            path.write_bytes(blob)
            if file_sha(path) != plan["artifact_sha256"][name]:
                raise ValueError("disk readback failed")
        (tmp / "plan.json").write_bytes(pilot.json_bytes(plan))
        tmp.rename(destination)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "build"))
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--archive", type=Path, default=Path(os.environ.get("F4UA_ARCHIVE", pilot.ROOT.parent / "F4UA.7z")))
    parser.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"))
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--base-esp", type=Path)
    parser.add_argument("--profile", required=True, type=Path, help="observed isolated active load order JSON")
    parser.add_argument("--approve-plan")
    parser.add_argument("--run", default="first")
    args = parser.parse_args()
    if (args.action == "build") != bool(args.approve_plan):
        parser.error("build requires --approve-plan; plan does not accept it")
    try:
        plan, artifacts = prepare(args.data, args.archive, args.tar, args.audit,
                                  args.base_esp or args.data / BASE_ESP,
                                  json.loads(args.profile.read_text(encoding="utf-8-sig")),
                                  approved_plan=args.approve_plan)
        if artifacts is not None:
            print(save_candidate(plan, artifacts, args.run))
        else:
            print(pilot.json_bytes(plan).decode("ascii"), end="")
    except (KeyError, OSError, ValueError, IndexError, struct.error, zlib.error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Phase 4.2.2–4.2.3 stopped: {exc}\n")


if __name__ == "__main__":
    main()
