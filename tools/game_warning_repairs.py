"""Apply reviewed fixed-width game-field changes to an already verified inline ESP."""
from collections import Counter
from dataclasses import dataclass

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


# Enable a rule only after its target, dependencies and runtime behavior are established.
APPROVED: tuple[FieldRepair, ...] = ()


def repair_game_fields(plugin, repairs=APPROVED):
    if not repairs:
        return plugin
    by_form = {}
    for rule in repairs:
        if (not 0 < rule.form < 0x01000000 or rule.signature not in SCHEMA or rule.occurrence < 0
                or not rule.before or len(rule.before) != len(rule.after) or rule.before == rule.after
                or not rule.evidence):
            raise ValueError("invalid game-field repair")
        if rule.field in SCHEMA[rule.signature] | {b"EDID", b"VMAD", b"XXXX"} or (rule.signature, rule.field) in {
                (b"GMST", b"DATA"), (b"QUST", b"NNAM"), (b"PERK", b"EPFD")}:
            raise ValueError("field outside the fixed-width game correction layer")
        targets = by_form.setdefault(rule.form, {})
        key = rule.field, rule.occurrence
        if key in targets:
            raise ValueError("duplicate game-field repair")
        targets[key] = rule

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
        for tag, _, value, end in fields(plugin[start:stop]):
            rule = targets.get((tag, occurrence[tag]))
            occurrence[tag] += 1
            if rule is None:
                continue
            if sig != rule.signature or rule in applied or plugin[start+value:start+end] != rule.before:
                raise ValueError("game-field source differs from the reviewed input")
            result[start+value:start+end] = rule.after
            applied.add(rule)
    if applied != set(repairs):
        raise ValueError("missing reviewed game-field target")
    return bytes(result)
