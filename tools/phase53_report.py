"""Collect independently verified Phase 5.3 readbacks into the private release report."""
import csv
import json

from tools.base_port import ARCHIVE, BUILD, PLAYSTATION_ARCHIVE, PLUGIN
from tools.phase12 import ROOT, write_atomic
from tools.phase12_inputs import file_sha, sha
from tools.phase53 import MODE_A, MODE_B, MODES, json_bytes


def main():
    out = BUILD / "phase53"

    def read(name):
        return json.loads((out / name).read_bytes())

    manifest = read("artifact-manifest.json")
    resources = read("regression-report.json")
    for mode in MODES:
        for name in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE):
            path = mode + "/" + name
            if file_sha(out / path) != manifest[mode][name] or resources["sha256"][path] != manifest[mode][name]:
                raise ValueError(f"Artifact differs from regression run: {path}")
    diagnostics = {mode: read("diagnostics-" + mode + ".json") for mode in (MODE_A, MODE_B)}
    for mode, report in diagnostics.items():
        if report["mode"] != mode or report["candidate_files"] != manifest[mode]:
            raise ValueError(f"Native diagnostics correspond to another package: {mode}")
        if any(row["added"] for row in report["raw_multiset_differences"].values()):
            raise ValueError(f"Unreviewed new diagnostics in {mode}")
    fields = read("field-readback.json")
    if fields["table_entries"] != read("strict-tables.json"):
        raise ValueError("Record readback and strict table counts differ")
    dictionary = read("dictionary-reconciliation.json")
    with (ROOT / "reports/phase53-dictionary-decisions.csv").open(encoding="utf-8", newline="") as f:
        decisions = {r["key_sha256"]: r for r in csv.DictReader(f)}
    # Attach the specific editorial decision to each contested approved caption.
    for row in dictionary:
        key = sha(row["field"].encode())
        if row["phase511"] == row["chosen"] and row["phase52"] != row["chosen"]:
            decision = decisions.pop(key)
            if decision["chosen_sha256"] != sha(row["chosen"].encode()):
                raise ValueError(f"Chosen caption differs at {key}")
            row["justification"] = decision["decision"]
    if decisions:
        raise ValueError("Unused dictionary decisions")
    write_atomic(out / "ui-dictionary-reconciliation.json", json_bytes(dictionary))
    result = dict(retail="pending private PS5 observations", release_baseline=MODE_A, artifacts=manifest,
                  installed_tests_passed=resources["tests_passed"], independent_rebuild_files=resources["deterministic_files"],
                  jpexs_classes=resources["jpexs_classes"], movies=resources["candidate_movies"],
                  archive_members=resources["bsarch_members_per_variant"], ui_coverage=resources["coverage_by_status"],
                  tables_and_fields=fields, font=read("terminal-font-report.json"), native=diagnostics,
                  strings_reviewed=len(read("stringid-reconciliation.json")),
                  dictionary_keys_reviewed=len(read("dictionary-reconciliation.json")),
                  game_repairs=len(read("record-differences.json")["changes"]))
    write_atomic(out / "combined-regression.json", json_bytes(result))
    print(out / "combined-regression.json")


if __name__ == "__main__":
    main()
