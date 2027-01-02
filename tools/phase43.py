"""Private PC DLC conversion. Never install or publish candidates."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import csv
import json
import mmap
import os
from pathlib import Path
import struct
import subprocess
import zlib

from tools.ck_warnings import check_dlc
from tools import base_records as br, phase4_audit as audit, phase42 as pilot, phase423 as ww, phase432 as vault
from tools.phase12_inputs import file_sha, parse_tables, sha

MODULES = {"workshop02": "F4UAContraptions", "workshop03": "F4UAVaultTec"}
D_HASHES = {pilot.PILOT: ww.PILOT_SHA,
            ww.ARCHIVE: "1088cab3eef32e927920f95a832f023ceb117aa6df2b8f666d8088ad077ef609",
            ww.COMPAT: "cb55026c15b1135caeca940183b836be242379add88c083cc271efd0aaff7cfc"}


def inventory(owner):
    names = audit.table_names(owner)
    with (pilot.ROOT / "reports/inventory.csv").open(encoding="utf-8-sig", newline="") as src:
        result = {}
        for row in csv.DictReader(src):
            kind = names.get(row["path"].lower().encode())
            if kind is not None:
                if kind in result:
                    raise ValueError("duplicate inventory binding")
                result[kind] = (row["sha256"], int(row["entries"]))
    if result.keys() != set(names.values()):
        raise ValueError("incomplete inventory")
    return result


def validate_inputs(report, graph, owner, raw_en, raw_ua):
    module = report["modules"][owner]
    if (report.get("status") != "audit_only_not_build_approval"
            or report["f4ua_sha256"] != pilot.ARCHIVE_SHA
            or graph[audit.BASE]["sha256"] != pilot.MASTER_SHA
            or not report["base_matches_pinned"] or report["masters"] != graph
            or module["english_sha256"] != pilot.hashes(raw_en)
            or module["f4ua_sha256"] != pilot.hashes(raw_ua)):
        raise ValueError("Phase 4.1 audit or installed master set changed")
    en, ua = map(parse_tables, (raw_en, raw_ua))
    if ({k: (sha(raw_ua[k]), len(ua[k])) for k in ua} != inventory(owner)
            or en.keys() != ua.keys() or any(en[k].keys() != ua[k].keys() for k in ua)):
        raise ValueError("inventory or StringID mismatch")
    return en, ua


def convert(master, masters, plugin, overlaps, english, ukrainian, source):
    owner = masters[-1]
    if tuple(audit.dependencies(master, owner)) != masters[:-1]:
        raise ValueError("source master index order differs")
    selected, records, missing, issues = pilot.classify(
        master, source, english, ukrainian, overlaps, owner=owner)
    # A table entry may be shared. Withhold it for every reference if a
    # single CELL needs CK review, including any otherwise eligible inline copy.
    long_cells = set()
    slots = {}
    for row in records:
        key = pilot.form_key(int(row["form"], 16), masters)
        row["form_owner"] = key[0]
        pairs = slots[key] = set()
        for f in row["fields"]:
            kind, sid = f["table"], int(f["id"], 16)
            if sid:
                pairs.add((kind, sid))
                if (row["signature"] == "CELL" and f["tag"] == "FULL"
                        and len(ukrainian[kind][sid]) > 33 and english[kind][sid] != ukrainian[kind][sid]):
                    long_cells.add((kind, sid))
    for row in records:
        key = pilot.form_key(int(row["form"], 16), masters)
        if slots[key] & long_cells:
            selected.pop(key, None)
            row["delivery"] = "held"
            row["reasons"].append("ck_cell_length_review")
    inline = {pair for key in selected for pair in slots[key]}
    merged, rows = ww.archive_tables(english, ukrainian, missing, issues, inline, ck_held=long_cells - issues.keys())
    check_dlc(master, english, merged)
    delivery = {(r["table"], r["id"]): r["delivery"] for r in rows}
    for row in records:
        for field in row["fields"]:
            field["table_candidate"] = delivery.get((field["table"], field["id"]), "empty_slot")
    blob, readback = pilot.build_plugin(master, selected, ukrainian, allowed_owners=(owner,),
                                        masters=masters, plugin=plugin)
    return blob, merged, {"readback": readback, "record_review": records, "table_review": rows,
                          "table_counts": dict(Counter(r["delivery"] for r in rows)),
                          "held_changed_records": len(records) - len(selected)}


def prepare(module, data, archive, tar, audit_path, base_esp, profile, *, wasteland=None,
            contraptions=None, vault_compat=False, approved_plan=None):
    if vault_compat and module != "workshop03":
        raise ValueError("Vault compatibility requires workshop03")
    if contraptions is not None and module != "workshop03":
        raise ValueError("Contraptions cannot be its own control")
    stem = MODULES[module]
    plugin, ba2 = stem + ".esp", stem + " - Main.ba2"
    owner = audit.MODULES[module]
    files = audit.index_data(data)
    if file_sha(archive) != pilot.ARCHIVE_SHA:
        raise ValueError("unreviewed translation archive")
    installed = [name for name in audit.MODULES.values() if name.casefold() in files]
    graph = audit.master_graph(files, installed)
    if owner not in graph:
        raise ValueError(f"missing target master: {owner}")
    masters = (*graph[owner]["masters"], owner)
    order = ww.validate_profile(profile, {n: graph[n] for n in installed if n != owner}, owner=owner)
    if any(order.index(dep) >= order.index(owner) for dep in masters[:-1]):
        raise ValueError("target dependency order invalid")
    raw_en, origins = audit.english_tables(files, owner)
    raw_ua = audit.translated_tables(archive, tar, owner)
    report = json.loads(audit_path.read_text(encoding="utf-8-sig"))
    english, ukrainian = validate_inputs(report, graph, owner, raw_en, raw_ua)
    with ExitStack() as stack:
        def checked(path, expected):
            stream = stack.enter_context(path.open("rb"))
            blob = stack.enter_context(mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ))
            if sha(blob) != expected:
                raise ValueError(f"input hash mismatch: {path.name}")
            return blob

        master = checked(files[owner.casefold()], graph[owner]["sha256"])
        base = checked(base_esp, pilot.BASE_ESP_SHA)
        pilot.inline_dependencies(base)
        source = pilot.index_records(master, masters)
        overlaps = defaultdict(list)

        def scan(blob, names):
            for key in pilot.index_records(blob, names, source):
                overlaps[key].append(names[-1])

        for name in order[1:-1]:
            if name != owner:
                scan(checked(files[name.casefold()], graph[name]["sha256"]), (*graph[name]["masters"], name))
        scan(base, (audit.BASE, ww.BASE_ESP))
        if wasteland is not None:
            if graph.get(pilot.OWNER, {}).get("sha256") != pilot.PILOT_MASTER_SHA:
                raise ValueError("Wasteland master mismatch")
            for name, digest in D_HASHES.items():
                blob = checked(wasteland / name, digest)
                if name.endswith(".esp"):
                    scan(blob, (*pilot.MASTERS, name))
                    order.append(name)
        if contraptions is not None:
            vault.scan_contraptions(contraptions, graph, checked, scan)
            order.insert(order.index(ww.COMPAT) if wasteland else len(order), vault.ESP)
        candidate, merged, plan = convert(master, masters, plugin, overlaps, english, ukrainian, source)
        conflicts = []
        for key, others in sorted(overlaps.items()):
            chain = sorted([owner, *others], key=order.index)
            conflicts.append({"form_owner": key[0], "object_id": f"{key[1]:06X}",
                              "signature": source[key][1].decode(), "override_order": chain,
                              "winner": chain[-1], "inline_override": False})
        artifacts = {plugin: candidate, ba2: ww.pack_tables(files, origins, raw_en, merged, owner=owner)}
        target_order = order.copy()
        target_order.insert(order.index(ww.COMPAT) if wasteland else len(order), plugin)
        plan.update(status="private_pc_candidate_pending_ck_and_game", module=module, table_owner=owner,
                    plugin_masters=masters, official_inputs=graph, base_esp_sha256=pilot.BASE_ESP_SHA,
                    translation_archive_sha256=pilot.ARCHIVE_SHA, english_sha256=pilot.hashes(raw_en),
                    ukrainian_sha256=pilot.hashes(raw_ua), english_archive=origins,
                    wasteland_inputs=D_HASHES if wasteland else {}, control_order=order,
                    candidate_order=target_order, overlaps=conflicts, artifact_sha256=pilot.hashes(artifacts))
        if owner == vault.OWNER:
            plan["contraptions_inputs"] = vault.HASHES if contraptions else {}
            plan.update(vault.review(master, source, plan, conflicts))
        if vault_compat:
            def dependency(name):
                return checked(files[name.casefold()], graph[name]["sha256"])

            patch, verification = vault.build_compat(master, masters, source, base, dependency(audit.BASE),
                                                      merged, overlaps, dependency)
            artifacts[vault.COMPAT] = patch
            target_order.insert(target_order.index(plugin) + 1, vault.COMPAT)
            plan["vault_compat"] = verification
            plan["artifact_sha256"] = pilot.hashes(artifacts)
            for row in conflicts:
                if (row["form_owner"], int(row["object_id"], 16)) == vault.MENU:
                    row["control_winner"] = row["winner"]
                    row["override_order"].append(vault.COMPAT)
                    row["winner"] = vault.COMPAT
                    row["inline_override"] = True
        digest = plan["plan_sha256"] = sha(pilot.json_bytes(plan))
        if approved_plan is not None and approved_plan != digest:
            raise ValueError("plan hash mismatch")
        return plan, artifacts if approved_plan is not None else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("plan", "build"))
    p.add_argument("--module", required=True, choices=tuple(MODULES))
    for name in ("data", "audit", "profile"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--base-esp", type=Path)
    p.add_argument("--wasteland", type=Path, help="verified configuration D artifact directory")
    p.add_argument("--vault-compat", action="store_true", help="include the reviewed Vault FLST patch")
    p.add_argument("--contraptions", type=Path, help="verified Contraptions ESP and BA2 directory for workshop03")
    p.add_argument("--archive", type=Path, default=Path(os.environ.get("F4UA_ARCHIVE", pilot.ROOT.parent / "F4UA.7z")))
    p.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"))
    p.add_argument("--approve-plan")
    p.add_argument("--run", default="first")
    args = p.parse_args()
    if (args.action == "build") != (args.approve_plan is not None):
        p.error("only build requires --approve-plan")
    try:
        plan, artifacts = prepare(args.module, args.data, args.archive, args.tar, args.audit,
                                  args.base_esp or args.data / ww.BASE_ESP,
                                  json.loads(args.profile.read_text(encoding="utf-8-sig")),
                                  wasteland=args.wasteland, contraptions=args.contraptions,
                                  vault_compat=args.vault_compat, approved_plan=args.approve_plan)
        if artifacts is None:
            print(pilot.json_bytes(plan).decode("ascii"), end="")
        else:
            print(ww.save_private(plan, artifacts, args.run, args.module))
    except (KeyError, ValueError, IndexError, OSError, struct.error, zlib.error, subprocess.CalledProcessError) as exc:
        p.exit(1, f"Phase 4.3 stopped: {exc}\n")


if __name__ == "__main__":
    main()
