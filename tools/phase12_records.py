"""Reviewed localized fields of eleven overrides in the pinned base master."""
from collections import Counter
from dataclasses import dataclass
import struct

from tools import poc, tables

QUEST = 0x000229EC
TOPIC = 0x001982CE
RESPONSE = 0x001982E0


@dataclass(frozen=True)
class Target:
    sig: bytes
    edid: str
    ids: dict


TARGETS = {
    0x0000000A: Target(b"MISC", "BobbyPin", {b"FULL": (0x1DB6B,)}),
    0x000EEBED: Target(b"WEAP", "fragGrenade", {b"FULL": (0x23D37,), b"DESC": (0,)}),
    0x0007C70C: Target(b"ARMO", "Armor_SpouseWeddingRing", {b"FULL": (0x2BD77,), b"DESC": (0,)}),
    0x000179FF: Target(b"NPC_", "Codsworth", {b"FULL": (0x1898B,)}),
    0x0001F228: Target(b"LCTN", "SanctuaryHillsLocation", {b"FULL": (0x1D5EE,)}),
    QUEST: Target(b"QUST", "MQ207", {b"FULL": (0x133AB,), b"CNAM": (0x315EF, 0x313E8, 0x31688),
                                      b"NNAM": (0x23D97, 0x1BEF9, 0x30A6F, 0x19764)}),
    TOPIC: Target(b"DIAL", "", {b"FULL": (0x290A2,)}),
    RESPONSE: Target(b"INFO", "", {b"NAM1": (0x29133,), b"RNAM": (0x29105,)}),
    0x0004A0AB: Target(b"PERK", "Toughness01", {b"FULL": (0x14A29,), b"DESC": (0x1D98C,)}),
    0x001C2294: Target(b"BOOK", "ValentineCaseFile_MysteriousStranger",
                       {b"FULL": (0x30DA2,), b"DESC": (0x31211,), b"CNAM": (0,)}),
    0x0015E019: Target(b"MESG", "YoureSpecialMessage",
                       {b"DESC": (0x2DFAD,), b"FULL": (0x2DF24,),
                        b"ITXT": (0x2E14B, 0x2E66F, 0x2E472, 0x2E42A, 0x2E470, 0x2E3B7, 0x2DEF4, 0x2E1E8)}),
}


def group_path(sig):
    top = b"QUST" if sig in (b"DIAL", b"INFO") else sig
    path = (top + bytes(4),)
    if sig in (b"DIAL", b"INFO"):
        path += (struct.pack("<II", QUEST, 10),)
    if sig == b"INFO":
        path += (struct.pack("<II", TOPIC, 7),)
    return path


GROUPS = {group_path(target.sig) for target in TARGETS.values()}


@dataclass
class Record:
    path: tuple
    detail: bytes
    parts: list


def read_plugin(data, *, master):
    detail, metadata, start = poc.record(data, 0, b"TES4")
    metadata = list(poc.fields(metadata))
    if master:
        flags, = struct.unpack_from("<I", detail)
        if flags & 0x81 != 0x81 or any(tag == b"MAST" for tag, _ in metadata):
            raise ValueError("expected a localized base master")
    records = {}
    groups = set()

    def visit(start, end, path):
        while start < end:
            if start + 24 > end:
                raise ValueError("truncated record header")
            sig, size, header = poc.HEADER.unpack_from(data, start)
            body = start + 24
            stop = start + size if sig == b"GRUP" else body + size
            if not body <= stop <= end:
                raise ValueError("record exceeds its parent")
            if sig == b"GRUP":
                child = path + (header,)
                key = tuple(group[:8] for group in child)
                if key in GROUPS:
                    # The installed ESM splits WEAP and NPC_ across top-level groups.
                    if key in groups and not master:
                        raise ValueError("duplicate group")
                    groups.add(key)
                    visit(body, stop, child)
                elif not master:
                    raise ValueError("unexpected group in candidate")
            else:
                flags, form = struct.unpack_from("<II", header)
                if form in TARGETS:
                    target = TARGETS[form]
                    if sig != target.sig or flags & 0x20 or form in records:
                        raise ValueError(f"unexpected signature, duplicate or deleted {form:08X}")
                    if tuple(g[:8] for g in path) != group_path(sig):
                        raise ValueError(f"wrong parent for {form:08X}")
                    parts = poc.decoded_fields(flags, data[body:stop])
                    edids = [v for t, v in parts if t == b"EDID"]
                    if edids != ([target.edid.encode() + b"\0"] if target.edid else []):
                        raise ValueError(f"unexpected EDID for {form:08X}")
                    records[form] = Record(path, header, parts)
                elif not master:
                    raise ValueError(f"extra record {form:08X}")
            start = stop

    visit(start, len(data), ())
    if records.keys() != TARGETS.keys() or groups != GROUPS:
        raise ValueError("missing Phase 1.2 record or group")
    return detail, metadata, records


@dataclass(frozen=True)
class Mapping:
    index: int
    path: str
    kind: str
    key: int
    english: bytes
    ukrainian: bytes


def resolve(form, parts, originals, translated):
    target = TARGETS[form]
    seen = Counter()
    stage = objective = response = None
    log = -1
    result = []
    for index, (tag, value) in enumerate(parts):
        if target.sig == b"QUST":
            if tag == b"INDX":
                stage, = struct.unpack_from("<H", value)
                log = -1
            elif tag == b"QSDT":
                log += 1
            elif tag == b"QOBJ":
                objective, = struct.unpack("<H", value)
        if target.sig == b"INFO" and tag == b"TRDA":
            if len(value) != 20:
                raise ValueError("unexpected INFO response header")
            response = value[4]
        if tag not in target.ids:
            continue
        occurrence = seen[tag]
        seen[tag] += 1
        expected = target.ids[tag]
        if occurrence >= len(expected) or value != struct.pack("<I", expected[occurrence]):
            raise ValueError(f"unreviewed {form:08X} {tag!r} occurrence or StringID")
        key = expected[occurrence]
        path = f"{target.sig.decode()}.{tag.decode()}[{occurrence}]"
        kind = ".strings"
        if tag in (b"DESC", b"CNAM"):
            kind = ".dlstrings"
        if (target.sig, tag) == (b"QUST", b"CNAM"):
            if stage is None or log < 0:
                raise ValueError("missing stage/log context")
            path = f"QUST.Stage[{stage}].Log[{log}].CNAM"
        elif (target.sig, tag) == (b"QUST", b"NNAM"):
            if objective is None:
                raise ValueError("missing objective context")
            path = f"QUST.Objective[{objective}].NNAM"
        elif (target.sig, tag) == (b"INFO", b"NAM1"):
            if response != 1:
                raise ValueError("unexpected voice response number")
            path, kind = f"INFO.Response[{response}].NAM1", ".ilstrings"
        source = target_text = b""
        if key:
            if key not in originals[kind] or key not in translated[kind]:
                raise ValueError(f"missing {kind} {key:08X} for {path}")
            source, target_text = originals[kind][key], translated[kind][key]
            tables.compare({key: source.decode()}, {key: target_text.decode()})
        result.append(Mapping(index, path, kind, key, source, target_text))
    if seen != {tag: len(keys) for tag, keys in target.ids.items()}:
        raise ValueError("missing reviewed localized field")
    return result


def plugin_header(count):
    header = struct.pack("<IIIHH", 0, 0, 0, 131, 0)
    parts = [(b"HEDR", struct.pack("<fII", 1.0, count, 0x800)),
             (b"CNAM", b"F4UA\0"), (b"MAST", b"Fallout4.esm\0"),
             (b"DATA", bytes(8)), (b"INTV", struct.pack("<I", 1))]
    return header, parts


def pack_record(sig, detail, parts):
    payload = b"".join(poc.pack_field(t, v) for t, v in parts)
    return poc.HEADER.pack(sig, len(payload), detail) + payload


def inline_header(header):
    # Store overrides uncompressed for reproducibility across zlib versions.
    flags, = struct.unpack_from("<I", header)
    return struct.pack("<I", flags & ~0x40000) + header[4:]


def build(records, mapping):
    tree = {}
    for form, record in records.items():
        group = tree
        for header in record.path:
            group = group.setdefault(header, {})
        parts = record.parts.copy()
        for field in mapping[form]:
            parts[field.index] = (parts[field.index][0], field.ukrainian + b"\0")
        group[form] = pack_record(TARGETS[form].sig, inline_header(record.detail), parts)

    def pack_group(group):
        children = []
        for key, child in group.items():
            if isinstance(child, dict):
                payload = pack_group(child)
                children.append(poc.HEADER.pack(b"GRUP", 24 + len(payload), key) + payload)
            else:
                children.append(child)
        return b"".join(children)

    return pack_record(b"TES4", *plugin_header(len(GROUPS) + len(records))) + pack_group(tree)


def verify(candidate, originals, mapping):
    detail, meta, records = read_plugin(candidate, master=False)
    if (detail, meta) != plugin_header(len(GROUPS) + len(TARGETS)):
        raise ValueError("unexpected TES4 flags, counts, or dependencies")
    if list(records) != list(originals):
        raise ValueError("record order differs from the master")
    preserved = 0
    for form, record in records.items():
        master = originals[form]
        if record.path != master.path or record.detail != inline_header(master.detail):
            raise ValueError(f"{form:08X} group, flags or header changed")
        if [t for t, _ in record.parts] != [t for t, _ in master.parts]:
            raise ValueError(f"{form:08X} subrecord layout changed")
        localized = {field.index: field.ukrainian + b"\0" for field in mapping[form]}
        for index, ((tag, actual), (_, source)) in enumerate(zip(record.parts, master.parts)):
            if actual != localized.get(index, source):
                raise ValueError(f"unexpected {form:08X} {tag!r} at subrecord {index}")
            preserved += index not in localized
    return preserved
