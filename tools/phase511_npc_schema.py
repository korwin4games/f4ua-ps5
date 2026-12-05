"""Independently check the optional NPC_ NAM7 float and reconcile the unmodified FO4Dump log."""
import argparse
from collections import Counter
import json
import mmap
from pathlib import Path

from tools.base_plugin import form_id
from tools.base_records import fields, payload, records
from tools.base_xedit import diagnostic_rows
from tools.phase12 import MASTER_SHA
from tools.phase12_inputs import file_sha

MISSING = b"Missing required members: NPC_ - Non-Player Character (Actor) \\ [52] NAM7 - Unused"


def npc_fields(data):
    values = {}
    for _, sig, detail, start, end in records(data, 0, len(data)):
        if sig != b"NPC_":
            continue
        form = form_id(detail)
        body = payload(data, detail, start, end)
        items = [body[i:j] for tag, _, i, j in fields(body) if tag == b"NAM7"]
        if form in values or len(items) > 1 or any(len(item) != 4 for item in items):
            raise ValueError(f"invalid NPC_ or NAM7 cardinality/width at {form:08X}")
        values[form] = items[0] if items else None
    return values


def reconcile(master, candidate, rows):
    missing = Counter(form for form, value in candidate.items() if value is None)
    if any(form not in master or master[form] != value for form, value in candidate.items()):
        raise ValueError("candidate introduces an NPC_ or changes NAM7")
    reported = Counter()
    count = 0
    for _, (sig, form), path, message, _ in rows:
        count += 1
        if sig == b"NPC_" and not path and message == MISSING:
            reported[int(form, 16)] += 1
    if reported != missing:
        raise ValueError("raw FO4Dump NAM7 occurrences differ from the independent binary scan")
    return dict(raw_fo4dump=count, independently_confirmed_schema_rows=reported.total(),
                other_raw_diagnostics=count-reported.total(), stock_npcs=len(master),
                stock_absent=sum(v is None for v in master.values()), candidate_npcs=len(candidate),
                candidate_absent=missing.total(), optional_field_validation_errors=0)


def inspect(path):
    with path.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
        return npc_fields(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("master", "candidate", "raw_log"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if file_sha(args.master) != MASTER_SHA:
        parser.error("unknown stock master")
    result = reconcile(inspect(args.master), inspect(args.candidate), diagnostic_rows(args.raw_log))
    result.update(candidate_sha256=file_sha(args.candidate), raw_log_sha256=file_sha(args.raw_log))
    print(json.dumps(result, indent=2))
