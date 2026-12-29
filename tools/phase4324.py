"""Read-only review of 0.7.0 overlap evidence. No automatic override edits."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

from tools import phase42, phase54, phase4_audit as audit
from tools.phase12_inputs import sha

HEX = re.compile(r"[0-9A-F]{8}")
REF = re.compile(r"(.+) (\w+\.esm):([0-9A-F]{6}) \[([0-9A-F]{8})\]")
ORDER = [audit.BASE, *audit.MODULES.values()]
GLYPHS = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ"
CASES = ("dialogue_choice_response", "codsworth_companion", "natural_pipboy_reload",
         "powered_workshop_terminal", "glyphs", "rollback")


def require(condition, why):
    if not condition:
        raise ValueError(why)


def unique(rows, fields):
    result = {}
    for row in rows:
        key = tuple(row[k] for k in fields)
        require(key not in result, f"duplicate {key}")
        result[key] = row
    return result


def crosscheck(rows, table):
    keys = ("dlc", "form")
    left, right = unique(rows, keys), unique(table, keys)
    require(left.keys() == right.keys() and left, "CSV/JSON pair mismatch")
    for key, row in left.items():
        other = right[key]
        require(row.keys() == other.keys(), "column mismatch")
        for field, value in row.items():
            actual = other[field]
            if isinstance(value, (list, dict)):
                actual = json.loads(actual)
            else:
                value = str(value)
            require(actual == value, f"{key} differs in {field}")
    return left


def slots(source):
    result = unique(source, ("field", "occurrence", "kind"))
    for key, slot in result.items():
        require(HEX.fullmatch(slot["id"]) and key[2] in (".strings", ".dlstrings", ".ilstrings"),
                "invalid text slot")
        require(all((slot[k] is None if slot["id"] == "00000000" else isinstance(slot[k], str))
                    for k in ("en", "ua")), "unresolved text")
    return result


def compare_slots(row):
    sides = [slots(row[k]) for k in ("base_texts", "dlc_texts")]
    changes = []
    for key in sorted(sides[0].keys() | sides[1].keys()):
        a, b = (side.get(key) for side in sides)
        reasons = []
        if a is None or b is None:
            reasons.append("base_only" if b is None else "dlc_only")
        else:
            if a["en"] != b["en"]:
                reasons.append("same_id_different_en" if a["id"] == b["id"] else "different_en")
            if a["ua"] != b["ua"]:
                reasons.append("different_ua")
        if reasons:
            changes.append(dict(slot=key, reasons=reasons,
                                ids={owner: item["id"] for owner, item in
                                     zip((row["owner"], row["dlc"]), (a, b)) if item}))
    return changes


def references(refs, order):
    result = Counter()
    for label, count in refs.items():
        match = REF.fullmatch(label)
        require(match and type(count) is int and count > 0, "invalid xEdit reference")
        path, owner, local, global_id = match.groups()
        require(phase42.form_key(int(global_id, 16), order) == (owner, int(local, 16)),
                f"xEdit owner mismatch {global_id}")
        result[f"{path} {owner}:{local}"] += count
    return dict(result)


def analyze(row, order, live=None):
    form, dlc = row["form"], row["dlc"]
    require(row["owner"] == audit.BASE and dlc in order[1:] and HEX.fullmatch(form)
            and form.startswith("00") and row["winner"] == "F4UABase.esp", "unexpected identity")
    flags = [int(row[k], 16) for k in ("base_flags", "dlc_flags")]
    xor = (flags[0] ^ flags[1]) & ~0x40000
    require(xor == int(row["xor_no_compression"], 16), "flag mismatch")
    partial = bool((flags[0] | flags[1]) & 0x4000)
    tags = set(row["changed_vs_stock"])
    bindings = sorted(tags & {"CTDA", "VMAD", "TIFC", "PNAM", "LNAM"})
    delta = {k: references(row["dlc_refs_" + k], order) for k in ("added", "absent")}
    texts = compare_slots(row)
    if live is not None:
        require(live["signature"] == row["type"] and live["partial"] == partial
                and int(live["flags_xor"], 16) == xor
                and set(live["changed_tags"]) == set(row["changed_vs_inline"]),
                f"live data drift {dlc}/{form}")
        require(set(bindings) <= live["binding_fields"].keys(), "missing binding evidence")
        for tag, (base, official) in live["binding_fields"].items():
            require((base != official) == (tag in live["changed_tags"]), f"field drift {tag}")
    # Keep human decisions separate from structural triage, especially on partial records.
    decision = row["risk"]
    require(decision in ("P0", "P1", "P2", "P3"), "unknown risk")
    if decision == "P0" or row["new_in_070"] or flags[1] & 0x20:
        queue = "investigate_now"
    elif "VMAD" in tags or form == "000CEA77":
        queue = "base_review"
    elif partial:
        queue = "partial_runtime"
    elif decision == "P3" and not xor and not any(delta.values()) and tags <= {"FULL"}:
        queue = "keep_review_text"
    else:
        queue = "dlc_review"
    return dict(form=form, dlc=dlc, signature=row["type"], queue=queue, reviewed_risk=decision,
                scope=row["scope"], partial=partial, binding_changes=bindings, text_changes=texts,
                reference_deltas=delta, action=row["action"], live_checked=live is not None)


def check_plan(plan, pairs):
    data = dict(plan)
    digest = data.pop("plan_sha256")
    require(sha(phase42.json_bytes(data)) == digest and data["full_six_dlc_scan"]
            and data["status"] == "pc_workshop_candidate"
            and data["artifact_sha256"]["F4UABase.esp"] == phase54.SAFE_ESP_SHA,
            "invalid candidate plan")
    order = data["candidate_order"][:7]
    require(order[0] == audit.BASE and set(order) == set(ORDER), "unexpected master order")
    active = unique((r for r in data["base_intersections"] if not r["removed_from_base"]),
                    ("module", "form"))
    require(active.keys() == pairs.keys(), "plan overlap mismatch")
    return order, active


def glyph_gaps(visible):
    return "".join(ch for ch in GLYPHS + GLYPHS.lower() + "'’ʼ" if ch not in visible)


def samples(tables, missing):
    """Greedy coverage, excluding markup. A match is only a possible UI test."""
    pool = []
    remaining = set(missing)
    for kind, table in sorted(tables.items()):
        for sid, raw in sorted(table.items()):
            text = re.sub(r"<[^>]*>", "", raw.decode("utf-8"))
            hits = remaining.intersection(text)
            if hits:
                pool.append((hits, kind, sid, len(text)))
    chosen = []
    while remaining and pool:
        hits, kind, sid, _ = max(pool, key=lambda x: (len(x[0] & remaining), -x[3]))
        found = hits & remaining
        if not found:
            break
        chosen.append(dict(kind=kind, id=f"{sid:08X}", glyphs="".join(sorted(found))))
        remaining -= found
    return dict(candidates=chosen, absent="".join(sorted(remaining)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json", type=Path)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--visible", type=Path, help="Manually verified on-screen text")
    parser.add_argument("--archive", type=Path, help="Verified PC Base BA2 for glyph selection")
    args = parser.parse_args()
    try:
        csv.field_size_limit(16 * 1024 * 1024)
        with args.csv.open(encoding="utf-8-sig", newline="") as stream:
            pairs = crosscheck(json.loads(args.json.read_text(encoding="utf-8-sig")), csv.DictReader(stream))
        require(len(pairs) == 166, "expected all 166 reviewed pairs")
        order, live = check_plan(json.loads(args.plan.read_text(encoding="utf-8-sig")), pairs) if args.plan else (ORDER, {})
        rows = [analyze(pairs[k], order, live.get(k)) for k in sorted(pairs)]
        visible = args.visible.read_text(encoding="utf-8-sig") if args.visible else ""
        report = dict(status="review_only", live_plan=bool(live), counts=Counter(r["queue"] for r in rows),
                      forms=len({r["form"] for r in rows}), cases=dict.fromkeys(CASES, "NOT_VERIFIED"),
                      missing_glyphs=glyph_gaps(visible), rows=rows)
        if args.archive:
            from tools.phase4321 import tables
            blob = args.archive.read_bytes()
            require(sha(blob) == phase54.GENERAL_SHA, "unexpected PC archive")
            report["glyph_search"] = samples(tables(blob, audit.BASE), report["missing_glyphs"])
        print(phase42.json_bytes(report).decode("ascii"), end="")
    except (KeyError, TypeError, IndexError, ValueError, OSError, csv.Error) as exc:
        parser.exit(1, f"Review stopped: {exc}\n")


if __name__ == "__main__":
    main()
