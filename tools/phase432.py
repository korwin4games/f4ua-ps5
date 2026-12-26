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


COMPAT = "F4UAVaultTecCompat.esp"
MENU = (audit.BASE, 0x24A046)


def menu_fields(data, rec):
    if rec is None:
        raise ValueError("missing Vault menu")
    path, sig, detail, *_ = rec
    if (sig != b"FLST" or len(path) != 1 or path[0][:8] != b"FLST" + bytes(4)
            or int.from_bytes(detail[:4], "little") & 0x20):
        raise ValueError("unexpected Vault menu identity or flags")
    raw = pilot.payload(data, rec)
    fields = [(tag, raw[v:e]) for tag, _, v, e in br.fields(raw)]
    if any(tag not in (b"EDID", b"FULL", b"LNAM") for tag, _ in fields):
        raise ValueError("unreviewed Vault menu field")
    return raw, fields


def menu_links(fields, masters):
    links = []
    for tag, value in fields:
        if tag == b"LNAM":
            if len(value) != 4:
                raise ValueError("invalid Vault LNAM size")
            links.append(pilot.form_key(int.from_bytes(value, "little"), masters))
    return links


def build_compat(master, masters, source, base, stock, merged, overlaps, dependency):
    """Forward the official ordered list using the verified base ESP's inline name."""
    from tools.phase423 import BASE_ESP
    if overlaps.get(MENU) != [BASE_ESP] or masters[-1] != OWNER or masters[0] != audit.BASE:
        raise ValueError("unreviewed Vault menu override chain")
    original = pilot.index_records(stock, (audit.BASE,), {MENU}).get(MENU)
    translated = pilot.index_records(base, (audit.BASE, BASE_ESP), {MENU}).get(MENU)
    rec = source.get(MENU)
    _, old = menu_fields(stock, original)
    base_raw, mod = menu_fields(base, translated)
    raw, dlc = menu_fields(master, rec)
    def metadata(fields):
        return [(tag, value) for tag, value in fields if tag not in (b"FULL", b"LNAM")]
    if (len({pilot.inline_header(r[2])[:4] for r in (original, translated, rec)}) != 1
            or metadata(old) != metadata(mod) or metadata(old) != metadata(dlc)
            or len(metadata(old)) != 1 or menu_links(old, masters) or menu_links(mod, masters)):
        raise ValueError("Vault menu baseline or metadata changed")
    links = menu_links(dlc, masters)
    if len(links) != 10 or len(set(links)) != 10 or MENU in links:
        raise ValueError("expected ten distinct Vault menu links")
    targets = {}
    for owner in sorted({name for name, _ in links}):
        if owner == OWNER:
            targets.update({key: source[key] for key in links if key[0] == owner and key in source})
        else:
            data = stock if owner == audit.BASE else dependency(owner)
            names = (*audit.dependencies(data, owner), owner)
            targets.update(pilot.index_records(data, names, {k for k in links if k[0] == owner}))
    if any(k not in targets or int.from_bytes(targets[k][2][:4], "little") & 0x20 for k in links):
        raise ValueError("missing or deleted Vault menu target")
    title = pilot.inline_full(base_raw)
    slots = br.localized(b"FLST", raw)
    if len(title) != 1 or not title[0] or len(slots) != 1 or not slots[0][-1]:
        raise ValueError("ambiguous Vault menu FULL")
    # Use only the pinned base name, never a global StringID substitution.
    sid = slots[0][-1]
    blob, report = pilot.build_plugin(master, {MENU: rec}, {".strings": {sid: title[0]}},
                                      allowed_owners=(audit.BASE,), masters=masters, plugin=COMPAT)
    _, meta, _ = poc.record(blob, 0, b"TES4")
    actual = tuple(meta[v:e-1].decode("ascii") for tag, _, v, e in br.fields(meta) if tag == b"MAST")
    result = pilot.index_records(blob, (*actual, COMPAT))
    out, fields = menu_fields(blob, result.get(MENU))
    if (actual != masters or list(result) != [MENU] or menu_links(fields, actual) != links
            or pilot.inline_full(out) != title):
        raise ValueError("Vault menu readback mismatch")
    report.update(form="0024A046", masters=actual, full_sha256=pilot.sha(title[0]),
                  full_matches_dlc=merged[".strings"][sid] == title[0],
                  ordered_links=[{"owner": k[0], "object_id": f"{k[1]:06X}",
                                  "signature": targets[k][1].decode()} for k in links])
    return blob, report
