"""Apply reviewed fixed-width game-field changes to an already verified inline ESP."""
from collections import Counter
from dataclasses import dataclass
import hashlib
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
class UnusedAliasBinding(FieldRepair):
    script: bytes
    script_offset: int
    property_name: bytes
    property_offset: int
    property_ordinal: int
    vmad_sha256: str
    risk: str
    runtime: str


MQ207_TEST_DOOR = UnusedAliasBinding(
    0x000229EC, b"QUST", b"VMAD", 0, bytes.fromhex("00000400ec290200"), bytes.fromhex("0000ffff00000000"),
    "Shipped QF_MQ206 fragment defaults the unused property to None. Stock quest 00048516 "
    "serializes unbound alias properties in this format. See docs/phase511-inherited.md.",
    b"Fragments:Quests:QF_MQ206_000229EC", 90, b"Alias_TestDoorRef", 489, 15,
    "ce884e6cb132272480891b2145383e586a3b8156985cbf80b4cc0836b868b430",
    "Low for the pinned base game. The absent alias has no executable consumer in the base scripts.",
    "Exercise MQ207 stages 30, 40 and 50, both Institute doors and the Father conversation "
    "on fresh and existing saves, including relaunch and rollback.",
)
APPROVED: tuple[FieldRepair, ...] = (MQ207_TEST_DOOR,)


def binding_span(rule, vmad, body):
    if (rule.signature != b"QUST" or rule.field != b"VMAD" or rule.occurrence != 0
            or vmad[:4] != struct.pack("<HH", 6, 2)
            or hashlib.sha256(vmad).hexdigest() != rule.vmad_sha256):
        raise ValueError("unexpected quest VMAD for reviewed alias binding")
    script = struct.pack("<H", len(rule.script)) + rule.script
    prop = struct.pack("<H", len(rule.property_name)) + rule.property_name
    prefix = prop + bytes((1, 1))  # Object property, Edited flag.
    if (not vmad.startswith(script, rule.script_offset) or vmad.count(prop) != 1
            or not vmad.startswith(prefix, rule.property_offset)):
        raise ValueError("reviewed fragment or object property differs")
    unused, alias, quest = struct.unpack("<HhI", rule.before)
    if (unused or alias < 0 or quest != rule.form or rule.after != struct.pack("<HhI", 0, -1, 0)
            or any(int.from_bytes(body[i:j], "little") == alias for tag, _, i, j in fields(body)
                   if tag in (b"ALST", b"ALLS", b"ALCS"))):
        raise ValueError("alias is defined or binding is not a local missing alias")
    start = rule.property_offset + len(prefix)
    return start, start + len(rule.before)


def repair_game_fields(plugin, repairs=APPROVED):
    if not repairs:
        return plugin
    by_form = {}
    for rule in repairs:
        if (not 0 < rule.form < 0x01000000 or rule.signature not in SCHEMA or rule.occurrence < 0
                or not rule.before or len(rule.before) != len(rule.after) or rule.before == rule.after
                or not rule.evidence):
            raise ValueError("invalid game-field repair")
        if (rule.field == b"VMAD" and not isinstance(rule, UnusedAliasBinding)
                or rule.field in SCHEMA[rule.signature] | {b"EDID", b"XXXX"}) or (rule.signature, rule.field) in {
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
        body = plugin[start:stop]
        for tag, _, value, end in fields(body):
            rule = targets.get((tag, occurrence[tag]))
            occurrence[tag] += 1
            if rule is None:
                continue
            if isinstance(rule, UnusedAliasBinding):
                left, right = binding_span(rule, body[value:end], body)
                value, end = value + left, value + right
            if sig != rule.signature or rule in applied or plugin[start+value:start+end] != rule.before:
                raise ValueError("game-field source differs from the reviewed input")
            result[start+value:start+end] = rule.after
            applied.add(rule)
    if applied != set(repairs):
        raise ValueError("missing reviewed game-field target")
    return bytes(result)
