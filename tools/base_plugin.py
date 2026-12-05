"""Map the base master, emit native group ancestry, and compare every override to its source."""
import csv
import io
import struct
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import zip_longest

from tools.base_records import SCHEMA, fields, inline_fields, localized, payload, records
from tools.phase12_records import inline_header, pack_record, plugin_header
from tools.poc import HEADER

# The original DialogueInstitute VMAD embeds 0100080E. Copying the structural
# parent into an ESP rebinds this property. Its dialogue child group can use
# the existing quest in Fallout4.esm. FO4Dump checks the assembled hierarchy.
MASTER_PARENTS = {0x0005E63E: b"QUST"}
MQ101 = 0x0001ED86


@dataclass
class Source:
    sig: bytes
    detail: bytes
    path: tuple
    start: int
    stop: int


def form_id(detail):
    return int.from_bytes(detail[4:8], "little")


def group_kind(detail):
    return int.from_bytes(detail[4:8], "little")


def encode_groups(tree):
    chunks = []
    for key, entry in tree.items():
        if isinstance(key, bytes):
            detail, children = entry
            data = encode_groups(children)
            chunks.append(HEADER.pack(b"GRUP", len(data) + HEADER.size, detail) + data)
        else:
            chunks.append(entry)
    return b"".join(chunks)


def verify_overrides(plugin, master, sources, texts, count):
    meta = pack_record(b"TES4", *plugin_header(count))
    if not plugin.startswith(meta):
        raise ValueError("wrong plugin dependencies, flags or count")
    intact = 0
    stream = records(plugin, len(meta), len(plugin))
    for actual, expected in zip_longest(stream, sources.values()):
        if actual is None or expected is None:
            raise ValueError("wrong number of overrides")
        path, sig, detail, start, stop = actual
        if (sig, detail, path) != (expected.sig, inline_header(expected.detail), expected.path):
            raise ValueError(f"changed group, record order or identity at {form_id(detail):08X}")
        before = payload(master, expected.detail, expected.start, expected.stop)
        after = plugin[start:stop]
        slots = {s: (kind, key) for _, s, _, _, kind, key in localized(sig, before)}
        for orig, new in zip_longest(fields(before), fields(after)):
            if orig is None or new is None or orig[0] != new[0]:
                raise ValueError("changed field sequence")
            tag, s, _, e = orig
            _, n, v, end = new
            if s in slots:
                kind, key = slots[s]
                value = texts[kind][key] if key else b""
                if after[v:end] != value + b"\0":
                    raise ValueError(f"incorrect inline text {sig!r}.{tag!r} on {form_id(detail):08X}")
            else:
                if after[n:end] != before[s:e]:
                    raise ValueError(f"changed unrelated field {sig!r}.{tag!r} on {form_id(detail):08X}")
                intact += 1
    return intact


def build_plugin(master, english, ukrainian, texts, held, corrections=None, *, stock_mq101=False,
                 selection_texts=None):
    # Keep the exact Phase 5.1 override set when the optional table layer is active.
    if selection_texts is None:
        selection_texts = texts
    sources, wanted = {}, set()
    parents, stats = {}, Counter()
    mapped, inlined = defaultdict(set), defaultdict(set)
    parent_rows = []
    report = io.StringIO(newline="")
    writer = csv.writer(report, lineterminator="\n")
    writer.writerow(("owner", "group_path", "signature", "form_id", "field", "field_occurrence",
                     "source_record_offset", "table", "string_id", "text_source", "delivery"))
    for path, sig, detail, start, stop in records(master, 0, len(master)):
        if sig not in SCHEMA:
            continue
        raw = payload(master, detail, start, stop)
        if sig == b"REFR" and b"FULL" not in raw:
            continue
        slots = localized(sig, raw)
        if not slots and sig not in (b"QUST", b"DIAL"):
            continue
        form = form_id(detail)
        eligible = (path[0][:4] not in (b"WRLD", b"CELL") and
                    not (int.from_bytes(detail[:4], "little") & 0x20))
        if stock_mq101 and path[0][:4] == b"QUST":
            # Keep the quest and its complete child group in the master for the gate retest.
            if form == MQ101 or (len(path) > 1 and group_kind(path[1]) == 10
                                 and int.from_bytes(path[1][:4], "little") == MQ101):
                eligible = False
        changed = any(key and selection_texts[kind][key] != english[kind][key] for _, _, _, _, kind, key in slots)
        parent = sig in (b"QUST", b"DIAL")
        if eligible and (changed or parent):
            if form in sources or not 0 < form < 0x01000000:
                raise ValueError(f"ambiguous or non-base FormID {form:08X}")
            if path[0][4:8] != bytes(4):
                raise ValueError("invalid master top group")
            sources[form] = Source(sig, detail, path, start, stop)
            if changed:
                wanted.add(form)
                for group in path[1:]:
                    group_type = group_kind(group)
                    if group_type not in (7, 10):
                        raise ValueError(f"unreviewed nested group {group_type}")
                    parent_id = int.from_bytes(group[:4], "little")
                    parents[parent_id] = {7: b"DIAL", 10: b"QUST"}[group_type]
        occurrences = Counter()
        group_label = "/".join([path[0][:4].decode()] + [
            f"{group_kind(g)}:{int.from_bytes(g[:4], 'little'):08X}" for g in path[1:]])
        for tag, offset, _, _, kind, key in slots:
            if key:
                if key not in english[kind]:
                    raise ValueError(f"unresolved {sig!r}.{tag!r} {form:08X} {key:08X}")
                mapped[kind].add(key)
            origin = ("empty" if not key else "format-hold" if (kind, key) in held
                      else "f4ua" if key in ukrainian[kind] else "english")
            if corrections and (kind, key) in corrections:
                origin = "f4ua-" + corrections[(kind, key)]
            row = ("Fallout4.esm", group_label, sig.decode(), f"{form:08X}", tag.decode(),
                   occurrences[tag], offset, kind[1:], f"{key:08X}", origin)
            if key and eligible and parent and not changed:
                parent_rows.append((form, row))
            else:
                delivery = "inline+archive" if eligible and changed else "archive"
                writer.writerow((*row, delivery if key else "empty"))
            occurrences[tag] += 1
    for form, sig in parents.items():
        if form not in sources or sources[form].sig != sig:
            raise ValueError(f"unresolved parent {sig!r} {form:08X}")
        if form in MASTER_PARENTS:
            if sig != MASTER_PARENTS[form] or form in wanted:
                raise ValueError(f"master-only structural parent has changed {form:08X}")
        else:
            wanted.add(form)
    for form, row in parent_rows:
        writer.writerow((*row, "inline+archive" if form in wanted else "archive"))
    sources = {form: record for form, record in sources.items() if form in wanted}
    tree, groups = {}, 0
    signatures = Counter()
    for form, source in sources.items():
        branch = tree
        for detail in source.path:
            # The retail master splits some top groups using distinct stamp metadata.
            # Keep those physical groups in their original sequence.
            key = detail
            if key not in branch:
                branch[key] = (detail, {})
                groups += 1
            branch = branch[key][1]
        raw = payload(master, source.detail, source.start, source.stop)
        slots = localized(source.sig, raw)
        for _, _, _, _, kind, key in slots:
            if key:
                inlined[kind].add(key)
        body = inline_fields(raw, slots, texts)
        branch[form] = HEADER.pack(source.sig, len(body), inline_header(source.detail)) + body
        signatures[source.sig.decode()] += 1
    count = groups + len(sources)
    plugin = pack_record(b"TES4", *plugin_header(count)) + encode_groups(tree)
    intact = verify_overrides(plugin, master, sources, texts, count)
    for kind in sorted(english):
        for key in sorted(english[kind].keys() - mapped[kind]):
            writer.writerow(("Fallout4.esm", "", "", "", "", "", "", kind[1:], f"{key:08X}",
                             "f4ua" if key in ukrainian[kind] else "english", "archive-unmapped"))
        stats[kind + "_mapped"] = len(mapped[kind])
        stats[kind + "_inline_changed"] = sum(texts[kind][k] != english[kind][k] for k in inlined[kind])
    return plugin, report.getvalue().encode("ascii"), dict(stats, overrides=len(sources), groups=groups,
                          unrelated_fields_verified=intact, signatures=dict(sorted(signatures.items())))
