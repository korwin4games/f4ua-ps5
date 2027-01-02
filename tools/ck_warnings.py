"""CELL byte budget and private multiset comparison of matched CK sessions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from tools import base_records as br, phase511_inventory as inventory
from tools.phase12_inputs import file_sha

LIMIT = 33
PAIR = ("interior name", "interior initialization")
WILDERNESS_REFS = frozenset({"00091D49", "001A618A", "0023A712"})
CELL_LABEL = re.compile(
    r"""(?i:\bCell)(?:[ \t]*[:=][ \t]*|[ \t]+)(?P<quote>['"]?)"""
    r"""(?P<label>Пустки)(?P=quote)(?=$|[\s,;()\[\]])"""
)


def reference_message(row, body):
    """Canonicalize one Cell label. Keep world, coordinates and all other text in the key."""
    if row["signature"] != "REFR" or row["form_id"] not in WILDERNESS_REFS:
        return body
    matches = list(CELL_LABEL.finditer(body))
    if len(matches) != 1:
        return body
    start, end = matches[0].span("label")
    return body[:start] + "Wilderness" + body[end:]


def check_dlc(master, english, delivered):
    """Reject newly overlong CELL.FULL, including IDs shared with other records."""
    for _, sig, detail, start, stop in br.records(master, 0, len(master)):
        if sig != b"CELL" or int.from_bytes(detail[:4], "little") & 0x20:
            continue
        for tag, _, _, _, kind, sid in br.localized(sig, br.payload(master, detail, start, stop)):
            if tag != b"FULL" or not sid:
                continue
            value = delivered[kind][sid]
            if value != english[kind][sid]:
                value.decode("utf-8")
                if len(value) > LIMIT:
                    raise ValueError(f"CELL.FULL {inventory.form_id(detail):08X}/{sid:08X} exceeds 33 bytes")


def messages(path):
    result = Counter()
    for row in inventory.ck_rows(path):
        body = row["diagnostic"].replace("\r\n", "\n")
        body = re.sub(r"^([A-Z0-9_]+:)\t(?:<CURRENT>\t)?\t*", r"\1 ", body)
        if row["signature"] == "REFR":
            body = reference_message(row, body)
        else:
            body = re.sub(r"(NavMesh ID [0-9A-F]+ in cell )'Пустки' (?=\()", r"\1'Wilderness' ", body)
        result[(row["category"], row["form_id"], body)] += 1
    if not result:
        raise ValueError("empty CK log")
    return result


def pairs(forms):
    return Counter((category, form) for form in forms for category in PAIR)


def analyze(stock, baseline, candidate, decisions=None):
    before = baseline - stock
    after = candidate - stock
    added = candidate - baseline
    removed = baseline - candidate
    errors = []
    if stock - baseline or stock - candidate:
        errors.append("incomplete or changed stock controls")
    if added:
        errors.append("new candidate diagnostics")
    if decisions is not None:
        def keys(counter):
            return Counter((cat, form) for cat, form, _ in counter.elements())
        if keys(before) != pairs(decisions):
            errors.append("published control differs from the expected CELL pairs")
        if keys(after) != pairs(k for k, changed in decisions.items() if not changed):
            errors.append("candidate differs from the approved exceptions")
        if keys(removed) != pairs(k for k, changed in decisions.items() if changed):
            errors.append("missing or unrelated removals")
    def rows(counter):
        return [dict(category=c, form=f, diagnostic=d, count=n) for (c, f, d), n in sorted(counter.items())]
    return dict(status="FAIL" if errors else "PASS", errors=errors,
                counts=[sum(c.values()) for c in (stock, baseline, candidate)],
                vanilla=sum((stock & baseline & candidate).values()), removed=rows(removed),
                new=rows(added), missing_stock=rows((stock - baseline) | (stock - candidate)),
                remaining=rows(after & baseline), published_delta=rows(before),
                approved_exceptions=sorted(k for k, changed in (decisions or {}).items()
                                           if not changed) if not errors else [])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("stock", "baseline"):
        p.add_argument("--" + key, required=True, type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--candidate", type=Path)
    mode.add_argument("--preflight081", action="store_true", help="validate published pairs before editing")
    p.add_argument("--manifest", type=Path, help="require the exact 0.8.1 CELL delta")
    args = p.parse_args()
    paths = [args.stock, args.baseline] + ([args.candidate] if args.candidate else [])
    if len({path.resolve() for path in paths}) != len(paths):
        p.error("use separately captured logs")
    logs = [messages(path) for path in paths]
    if not all(any("FillAttackSecondsFromAnimation" in msg for _, _, msg in log) for log in logs):
        p.error("missing CK load marker")
    if args.preflight081:
        from tools.cell081 import targets
        if args.manifest:
            p.error("preflight does not use candidate metadata")
        delta = logs[1] - logs[0]
        valid = not (logs[0] - logs[1]) and Counter((c, f) for c, f, _ in delta.elements()) == pairs(targets())
        print(json.dumps(dict(status="PASS" if valid else "FAIL", published_delta=list(delta.elements()),
                              counts=[sum(log.values()) for log in logs],
                              logs_sha256=[file_sha(path) for path in paths]), indent=2))
        return int(not valid)
    decisions = None
    if args.manifest:
        from tools.cell081 import targets
        report = json.loads(args.manifest.read_bytes())
        rows = report["decisions"]
        decisions = {r["form"]: r["changed"] for r in rows}
        if (report["version"] != "0.8.1" or len(rows) != 24 or set(decisions) != set(targets())
                or not all(type(v) is bool for v in decisions.values()) or not any(decisions.values())):
            p.error("invalid CELL manifest")
    result = analyze(*logs, decisions=decisions)
    result["logs_sha256"] = [file_sha(path) for path in paths]
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
