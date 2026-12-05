"""Write aggregate metadata from the private per-occurrence inventories."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path


def read_rows(path):
    with path.open(encoding="utf8") as stream:
        return [json.loads(line) for line in stream]


def summarize(warnings, localization):
    def identity(row):
        return row["form_id"], row["field"], row["comparison_message"]

    for tool, category in sorted({(r["tool"], r["category"]) for r in warnings}):
        rows = [r for r in warnings if (r["tool"], r["category"]) == (tool, category)]
        def run(label):
            return [r for r in rows if r["run"] == label]
        base, corrected = run("phase51"), run("phase511")
        before, after = [Counter(map(identity, group)) for group in (base, corrected)]
        info = sum(r["status"] in ("summary", "informational", "tool limitation") for r in corrected)
        schema = sum(r["status"] == "schema discrepancy" for r in corrected)
        game_tool = tool in ("CK", "FO4Dump")
        yield dict(tool=tool, category=category, stock=len(run("master")) if game_tool else "",
                   empty_control=len(run("control")) if game_tool else "",
                   historical=len(run("historical-menu" if tool == "CK" else "standard")) if game_tool else "",
                   phase51=len(base), corrected=len(corrected), cleared=(before-after).total(),
                   new=(after-before).total(), repeated_rows=sum(r["occurrence"] > 1 for r in corrected),
                   summary_or_info=info, schema_discrepancy=schema, scanner_false_positive=0,
                   open_review=len(corrected)-info-schema, risk=rows[0]["risk"],
                   verification="Compared per-form, field and message counts against both controls" if game_tool else rows[0]["verification"],
                   correction_or_blocker=rows[0]["correction_or_blocker"])
    categories = Counter((r["category"], r["status"]) for r in localization)
    for (category, status), count in sorted(categories.items()):
        resolved = status in ("translated", "corrected")
        review = status in ("unresolved dynamic text", "markup review", "text review", "English fallback", "actionable")
        yield dict(tool="Python", category=category+" / "+status, stock="", empty_control="", historical="",
                   phase51=count, corrected=0 if resolved else count, cleared=count if resolved else 0,
                   new=0, repeated_rows="", summary_or_info="", schema_discrepancy="",
                   scanner_false_positive=count if status == "scanner false positive" else 0,
                   open_review=count if review else 0, risk="display", verification="Per-key comparison with built BA2",
                   correction_or_blocker=status)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("warning_inventory", type=Path)
    p.add_argument("localization_inventory", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    rows = list(summarize(read_rows(args.warning_inventory), read_rows(args.localization_inventory)))
    with args.output.open("w", newline="", encoding="utf8") as stream:
        w = csv.DictWriter(stream, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
