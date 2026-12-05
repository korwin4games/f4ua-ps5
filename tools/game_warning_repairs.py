"""Apply reviewed fixed-width game-field changes to an already verified inline ESP."""
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
import hashlib
from pathlib import Path
import struct

from tools.base_plugin import form_id
from tools.base_records import SCHEMA, fields, records


@dataclass(frozen=True)
class FieldRepair:
    form: int
    signature: bytes
    field: bytes
    occurrence: int
    before: bytes
    after: bytes
    evidence: str


@dataclass(frozen=True)
class UnusedObjectBinding(FieldRepair):
    script: bytes
    script_offset: int
    property_name: bytes
    property_offset: int
    property_ordinal: int
    vmad_sha256: str
    risk: str
    runtime: str


def load_reviewed_bindings():
    manifest = Path(__file__).resolve().parents[1] / "reports/phase511-game-corrections.csv"
    with manifest.open(encoding="ascii", newline="") as stream:
        for row in csv.DictReader(stream):
            yield UnusedObjectBinding(
                int(row["form_id"], 16), row["signature"].encode(), b"VMAD", 0,
                bytes.fromhex(row["expected"]), bytes.fromhex(row["corrected"]),
                row["evidence"] + " "
                f"Owning PEX SHA-256 {row['pex_sha256']}. See docs/phase511-inherited.md.",
                row["script"].encode(), int(row["script_offset"]), row["property"].encode(),
                int(row["property_offset"]), int(row["property_ordinal"]), row["vmad_sha256"],
                row["risk"], row["runtime_check"],
            )


APPROVED = tuple(load_reviewed_bindings())


def validate_missing_targets(master, rules):
    expected_missing = {int.from_bytes(r.before[4:], "little") for r in rules
                        if isinstance(r, UnusedObjectBinding) and r.before[2:4] == b"\xff\xff"}
    if expected_missing and any(form_id(header) in expected_missing for _, _, header, _, _ in records(master, 0, len(master))):
        raise ValueError("reviewed missing object exists in the input master")


def binding_span(rule, vmad, body):
    if (rule.signature not in (b"QUST", b"TERM", b"INFO") or rule.field != b"VMAD" or rule.occurrence != 0
            or vmad[:4] != struct.pack("<HH", 6, 2)
            or hashlib.sha256(vmad).hexdigest() != rule.vmad_sha256):
        raise ValueError("unexpected quest VMAD for reviewed alias binding")
    script = struct.pack("<H", len(rule.script)) + rule.script
    prop = struct.pack("<H", len(rule.property_name)) + rule.property_name
    prefix = prop + bytes((1, 1))  # Object property, Edited flag.
    if (not vmad.startswith(script, rule.script_offset) or vmad.count(prefix + rule.before) != 1
            or not vmad.startswith(prefix, rule.property_offset)):
        raise ValueError("reviewed fragment or object property differs")
    unused, alias, target = struct.unpack("<HhI", rule.before)
    if unused or not target or alias < -1 or rule.after != struct.pack("<HhI", 0, -1, 0):
        raise ValueError("invalid reviewed Object v2 binding")
    if alias >= 0:
        if rule.signature != b"QUST" or target != rule.form or any(
                int.from_bytes(body[i:j], "little") == alias for tag, _, i, j in fields(body)
                if tag in (b"ALST", b"ALLS", b"ALCS")):
            raise ValueError("alias is defined or binding is not a local missing alias")
    start = rule.property_offset + len(prefix)
    return start, start + len(rule.before)


def repair_game_fields(plugin, repairs=APPROVED):
    if not repairs:
        return plugin
    by_form = defaultdict(lambda: defaultdict(list))
    for rule in repairs:
        if (not 0 < rule.form < 0x01000000 or rule.signature not in SCHEMA or rule.occurrence < 0
                or not rule.before or len(rule.before) != len(rule.after) or rule.before == rule.after
                or not rule.evidence):
            raise ValueError("invalid game-field repair")
        if (rule.field == b"VMAD" and not isinstance(rule, UnusedObjectBinding)
                or rule.field in SCHEMA[rule.signature] | {b"EDID", b"XXXX"}) or (rule.signature, rule.field) in {
                (b"GMST", b"DATA"), (b"QUST", b"NNAM"), (b"PERK", b"EPFD")}:
            raise ValueError("field outside the fixed-width game correction layer")
        by_form[rule.form][rule.field, rule.occurrence].append(rule)

    # Operate only on the inline payload. Group/record headers, masters and order cannot be rewritten.
    result = bytearray(plugin)
    applied = set()
    for _, sig, detail, start, stop in records(plugin, 0, len(plugin)):
        targets = by_form.get(form_id(detail))
        if not targets:
            continue
        if int.from_bytes(detail[:4], "little") & 0x40000:
            raise ValueError("expected uncompressed verified override")
        occurrence = Counter()
        body = plugin[start:stop]
        for tag, _, value, end in fields(body):
            selected = targets.get((tag, occurrence[tag]), ())
            occurrence[tag] += 1
            spans = []
            for rule in selected:
                left, right = value, end
                if isinstance(rule, UnusedObjectBinding):
                    low, high = binding_span(rule, body[value:end], body)
                    left, right = value + low, value + high
                if sig != rule.signature or rule in applied or body[left:right] != rule.before:
                    raise ValueError("game-field source differs from the reviewed input")
                if any(left < high and low < right for low, high in spans):
                    raise ValueError("overlapping game-field repairs")
                spans.append((left, right))
                result[start+left:start+right] = rule.after
                applied.add(rule)
    if applied != set(repairs):
        raise ValueError("missing reviewed game-field target")
    return bytes(result)
