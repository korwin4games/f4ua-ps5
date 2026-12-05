"""Compare the native readbacks for one candidate with its corresponding Phase 5.1.1 ESP."""
import argparse
from collections import Counter
import json
from pathlib import Path

from tools.base_port import ARCHIVE, BUILD, PLAYSTATION_ARCHIVE, PLUGIN
from tools.phase12 import MASTER_SHA, write_atomic
from tools.phase12_inputs import file_sha
from tools.phase511_inventory import ck_rows, dump_rows
from tools.phase511_npc_schema import inspect, reconcile
from tools.base_xedit import diagnostic_rows
from tools.phase53 import BASE_BA2, BASE_ESP_A, BASE_ESP_B, MODE_A, MODE_B, json_bytes


def read_native(folders, hashes):
    cli, gui, dump = folders
    for folder in folders:
        for name, expected in hashes.items():
            if file_sha(folder / "Data" / name) != expected:
                raise ValueError(f"Wrong staged {name} in {folder}")
    master = dump / "Data/Fallout4.esm"
    if file_sha(master) != MASTER_SHA or not (dump / "dump.err").read_bytes().rstrip().endswith(b"All Done."):
        raise ValueError("FO4Dump readback incomplete or wrong master")
    report = {}
    raw = {}
    for key, directory in (("ck_generate_warnings", cli), ("ck_active_gui", gui)):
        log = directory / "EditorWarnings.txt"
        rows = list(ck_rows(log))
        if not any("FillAttackSecondsFromAnimation" in r["diagnostic"] for r in rows):
            raise ValueError(f"Incomplete CK load in {directory}")
        raw[key] = Counter(row["diagnostic"] for row in rows)
        report[key] = dict(raw=len(rows), tagged=sum(r["tagged"] for r in rows),
                           current=sum(r["current"] for r in rows), log_sha256=file_sha(log),
                           categories=dict(Counter(r["category"] for r in rows)))
    result = json.loads((gui / "result.json").read_bytes())
    if PLUGIN.lower() not in result["title"].lower() or not report["ck_active_gui"]["current"]:
        raise ValueError("Active file was not confirmed")
    counter, = result["counter"]
    report["ck_active_gui"]["window_count"] = int(counter.removeprefix("Total Warnings: "))
    log = dump / "dump.out"
    rows = list(dump_rows(log))
    raw["fo4dump"] = Counter((r["signature"], r["form_id"], r["field"], r["diagnostic"]) for r in rows)
    report["fo4dump"] = reconcile(inspect(master), inspect(dump / "Data" / PLUGIN), diagnostic_rows(log))
    report["fo4dump"].update(log_sha256=file_sha(log), categories=dict(Counter(r["category"] for r in rows)))
    return raw, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=(MODE_A, MODE_B))
    for option in ("--before", "--after"):
        parser.add_argument(option, required=True, nargs=3, type=Path, metavar=("CK_CLI", "CK_GUI", "FO4DUMP"))
    args = parser.parse_args()
    out = BUILD / "phase53"
    package = out if args.mode == MODE_B else BUILD / "phase53-developer" / args.mode
    manifest = json.loads((package / "artifact-manifest.json").read_bytes())[args.mode]
    baseline = {PLUGIN: BASE_ESP_A if args.mode == MODE_A else BASE_ESP_B, ARCHIVE: BASE_BA2, PLAYSTATION_ARCHIVE: BASE_BA2}
    before, baseline_report = read_native(args.before, baseline)
    after, final_report = read_native(args.after, manifest)
    diff = {tool: dict(added=(after[tool] - before[tool]).total(), removed=(before[tool] - after[tool]).total())
            for tool in before}
    report = dict(mode=args.mode, baseline_files=baseline, candidate_files=manifest,
                  phase511=baseline_report, phase53=final_report, raw_multiset_differences=diff)
    dest = out / ("diagnostics-" + args.mode + ".json")
    write_atomic(dest, json_bytes(report))
    if any(d["added"] for d in diff.values()):
        raise ValueError(f"New native diagnostics require review in {dest}")
    print(dest)


if __name__ == "__main__":
    main()
