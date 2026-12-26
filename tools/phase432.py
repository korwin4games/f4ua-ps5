"""Vault-Tec Workshop metadata and configuration E checks. No game text is exported."""
from collections import Counter, defaultdict

from tools import base_records as br, phase42 as pilot, phase4_audit as audit, poc

OWNER = audit.MODULES["workshop03"]
CONTRAPTIONS = audit.MODULES["workshop02"]
ESP = "F4UAContraptions.esp"
ARCHIVE = "F4UAContraptions - Main.ba2"
HASHES = {ESP: "fa255e62bb651e6a9a1e9935820bdad80db7317dd1075684eebe8efcf94ab173",
          ARCHIVE: "5e4b7de47de28333284450742b729eff9ebf9676fa30f73bdf069d07b6308b91"}


def scan_contraptions(directory, graph, checked, scan):
    if CONTRAPTIONS not in graph:
        raise ValueError("missing Contraptions master")
    checked(directory / ARCHIVE, HASHES[ARCHIVE])
    blob = checked(directory / ESP, HASHES[ESP])
    masters = (*graph[CONTRAPTIONS]["masters"], CONTRAPTIONS)
    _, meta, _ = poc.record(blob, 0, b"TES4")
    names = [meta[v:e] for tag, _, v, e in br.fields(meta) if tag == b"MAST"]
    if names != [name.encode("ascii") + bytes(1) for name in masters]:
        raise ValueError("Contraptions ESP master order mismatch")
    scan(blob, (*masters, ESP))


def review(master, source, plan, conflicts):
    """Index all INFO responses, including repeated and unchanged IDs, and quest slots."""
    winners = {(r["form_owner"], int(r["object_id"], 16)): r["winner"] for r in conflicts}
    tables = {(r["table"], int(r["id"], 16)): r for r in plan["table_review"]}
    responses = defaultdict(list)
    quests = []
    for key, rec in source.items():
        _, sig, detail, *_ = rec
        if sig not in (b"INFO", b"DIAL", b"QUST") or int.from_bytes(detail[:4], "little") & 0x20:
            continue
        counts = Counter()
        for tag, _, _, _, kind, sid in br.localized(sig, pilot.payload(master, rec)):
            ordinal = counts[tag]
            counts[tag] += 1
            if not sid:
                continue
            row = tables[kind, sid]
            binding = {"form_owner": key[0], "object_id": f"{key[1]:06X}",
                       "source_form": f"{pilot.form_id(detail):08X}", "signature": sig.decode(),
                       "field": tag.decode(), "occurrence": ordinal, "winner": winners.get(key, OWNER)}
            if kind == ".ilstrings":
                if (sig, tag) != (b"INFO", b"NAM1"):
                    raise ValueError("unexpected voice table binding")
                responses[sid].append(binding)
            else:
                quests.append({**binding, "table": kind, "id": row["id"], "delivery": row["delivery"]})
    dialogue = []
    for (kind, sid), row in tables.items():
        if kind != ".ilstrings":
            continue
        bindings = responses[sid]
        if (not bindings) != (row["delivery"] == "held_unmapped"):
            raise ValueError("ILSTRINGS binding disagrees with delivery")
        dialogue.append({"id": row["id"], "delivery": row["delivery"], "bindings": bindings})
    return {"dialogue_review": dialogue, "quest_and_topic_fields": quests,
            "dialogue_counts": dict(Counter(r["delivery"] for r in dialogue)),
            "table_sizes": dict(Counter(k for k, _ in tables))}
