"""Private PC Base variant with five reviewed overrides delegated to official masters."""
import argparse
from contextlib import ExitStack
from itertools import zip_longest
import io
import json
import mmap
from pathlib import Path
import struct
import zlib

from tools import base_assets, base_records as br, phase4_audit as audit, phase42 as pilot
from tools import phase423 as ww, phase43, phase432 as vault, phase54, poc
from tools.phase12_inputs import ba2_directory, parse_tables, sha
from tools.phase12_records import inline_header, pack_record, plugin_header

TARGETS = {**ww.REVIEWED, vault.MENU[1]: b"FLST"}
BASE_ARCHIVE = "F4UABase - Main.ba2"
PACKAGES = {
    "workshop01": {pilot.PILOT: ww.PILOT_SHA, ww.ARCHIVE: phase43.D_HASHES[ww.ARCHIVE]},
    "workshop02": vault.HASHES,
    "workshop03": {
        "F4UAVaultTec.esp": "a7e78102e3310363f03b2434b3658c7ccec4c59716fb286ae9eb167f5238662f",
        "F4UAVaultTec - Main.ba2": "2b284e79fa5806b6a55b48056133cff21e773c239fa8c4b4b30d8c6f5fbbce3d"}}


def tables(blob, owner):
    stream = io.BytesIO(blob)
    names = audit.table_names(owner)
    rows = [row for row in ba2_directory(stream) if row[0] in names]
    if len(rows) != 3 or {r[0] for r in rows} != names.keys():
        raise ValueError("missing or duplicate archive table")
    return parse_tables({names[r[0]]: base_assets.extract(stream, r) for r in rows})


def checked_title(stock, original, esp, override, texts, form):
    sig = TARGETS[form]
    for rec in (original, override):
        if (rec is None or rec[1] != sig or len(rec[0]) != 1 or rec[0][0][:8] != sig + bytes(4)
                or pilot.form_id(rec[2]) != form or int.from_bytes(rec[2][:4], "little") & 0x20):
            raise ValueError(f"unexpected Base target {form:08X}")
    raw = pilot.payload(stock, original)
    slots = br.localized(sig, raw)
    if len(slots) != 1 or slots[0][0] != b"FULL" or not slots[0][-1]:
        raise ValueError("ambiguous Base FULL")
    kind, sid = slots[0][-2:]
    title = texts[kind][sid]
    if (not title or inline_header(original[2]) != override[2]
            or br.inline_fields(raw, slots, texts) != pilot.payload(esp, override)):
        raise ValueError(f"Base BA2 title or nontext mismatch {form:08X}")
    return {"form": f"{form:08X}", "signature": sig.decode(), "table": kind,
            "id": f"{sid:08X}", "full_sha256": sha(title)}


def strip(esp):
    """Copy all physical groups verbatim except the five direct children and size/count fields."""
    pilot.inline_dependencies(esp)
    _, meta, pos = poc.record(esp, 0, b"TES4")
    if meta[:4] != b"HEDR":
        raise ValueError("missing HEDR")
    count = struct.unpack_from("<I", meta, 10)[0]
    if esp[:pos] != pack_record(b"TES4", *plugin_header(count)):
        raise ValueError("unexpected Base header")
    chunks, removed, empty = [], set(), 0
    while pos < len(esp):
        detail, body, end = poc.record(esp, pos, b"GRUP", group=True)
        if detail[:4] not in TARGETS.values():
            chunks.append(esp[pos:end])
        else:
            parts = []
            for path, sig, hdr, start, stop in br.records(body, 0, len(body)):
                if path or sig != detail[:4] or detail[4:8] != bytes(4):
                    raise ValueError("unexpected Base group")
                form = pilot.form_id(hdr)
                if form in TARGETS:
                    if TARGETS[form] != sig or form in removed:
                        raise ValueError("ambiguous removal")
                    removed.add(form)
                else:
                    parts.append(body[start-poc.HEADER.size:stop])
            if parts:
                kept = b"".join(parts)
                chunks.append(poc.HEADER.pack(b"GRUP", len(kept) + poc.HEADER.size, detail) + kept)
            else:
                empty += 1
        pos = end
    if removed != TARGETS.keys():
        raise ValueError("incomplete Base removal")
    header = pack_record(b"TES4", *plugin_header(count - len(removed) - empty))
    result = header + b"".join(chunks)
    pilot.inline_dependencies(result)

    def retained(blob, skip):
        _, _, offset = poc.record(blob, 0, b"TES4")
        for path, sig, hdr, start, stop in br.records(blob, offset, len(blob)):
            if pilot.form_id(hdr) not in skip:
                yield path, blob[start-poc.HEADER.size:stop]
    if any(a != b for a, b in zip_longest(retained(esp, removed), retained(result, set()))):
        raise ValueError("retained record or group ancestry changed")
    return result


def review_overlap(esp, base_record, master, record):
    """Triage only. Raw references and localized IDs still need owner-aware xEdit review."""
    def unpack(blob, rec):
        raw = pilot.payload(blob, rec)
        fields = {}
        sequence = []
        for tag, _, start, end in br.fields(raw):
            sequence.append(tag)
            fields.setdefault(tag, []).append(raw[start:end])
        return fields, sequence, int.from_bytes(rec[2][:4], "little") & ~0x40000

    left, order, flags = unpack(esp, base_record)
    right, sequence, official = unpack(master, record)
    changed = sorted(k.decode("ascii") for k in left.keys() | right.keys() if left.get(k) != right.get(k))
    partial = bool((flags | official) & 0x4000)
    risk = "P2" if partial or record[1] == b"LCTN" else "P1"
    if not partial and not (official & 0x20) and order == sequence and flags == official:
        if risk != "P2" and set(changed) <= {"FULL"}:
            risk = "P3"
    # Hash ordered occurrences separately. Identical bytes alone cannot resolve MAST.
    binding_fields = {
        tag: [[sha(value) for value in side.get(tag.encode(), [])] for side in (left, right)]
        for tag in ("CTDA", "VMAD", "TIFC", "PNAM", "LNAM")
        if tag.encode() in left or tag.encode() in right}
    return dict(priority_hint=risk, changed_tags=changed, flags_xor=f"{flags ^ official:08X}",
                partial=partial, deleted=bool(official & 0x20), binding_fields=binding_fields,
                field_order_changed=order != sequence, requires_review=True)


def candidate_names(artifacts, order):
    """Keep the verified payloads but change both Wasteland filenames as one unit."""
    names = {pilot.PILOT: "F4UAWasteland.esp", ww.ARCHIVE: "F4UAWasteland - Main.ba2"}
    if (pilot.PILOT in artifacts) != (ww.ARCHIVE in artifacts) or set(names.values()) & artifacts.keys():
        raise ValueError("incomplete or duplicate Wasteland pair")
    return ({names.get(k, k): v for k, v in artifacts.items()}, [names.get(k, k) for k in order])


def prepare(data, base_dir, modules=None, *, audited=None, profile=None, approved=None, candidate=False):
    modules = {} if modules is None else modules
    files = audit.index_data(data)
    if not set(modules) <= PACKAGES.keys():
        raise ValueError("unsupported DLC")
    installed = [n for n in audit.MODULES.values() if n.casefold() in files]
    graph = audit.master_graph(files, [audit.BASE, *installed])
    if installed:
        if (not audited or audited.get("status") != "audit_only_not_build_approval"
                or any(audited["masters"].get(k) != v for k, v in graph.items())):
            raise ValueError("installed masters differ from Phase 4.1 audit")
        order = ww.validate_profile(profile, {n: graph[n] for n in installed}, owner=installed[0])
    else:
        order = [audit.BASE, ww.BASE_ESP]
        if profile is not None and profile != order:
            raise ValueError("unexpected Base-only order")
    if graph[audit.BASE]["sha256"] != pilot.MASTER_SHA:
        raise ValueError("unreviewed base master")
    with ExitStack() as stack:
        def mapped(name):
            stream = stack.enter_context(files[name.casefold()].open("rb"))
            blob = stack.enter_context(mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ))
            if sha(blob) != graph[name]["sha256"]:
                raise ValueError("master changed during scan")
            return blob

        def pinned(path, digest):
            blob = path.read_bytes()
            if sha(blob) != digest:
                raise ValueError(f"input fingerprint changed: {path.name}")
            return blob

        esp = pinned(base_dir / ww.BASE_ESP, pilot.BASE_ESP_SHA)
        ba2 = pinned(base_dir / BASE_ARCHIVE, phase54.GENERAL_SHA)
        texts = tables(ba2, audit.BASE)
        base = pilot.index_records(esp, (audit.BASE, ww.BASE_ESP))
        wanted = {(audit.BASE, f) for f in TARGETS}
        stock = mapped(audit.BASE)
        originals = pilot.index_records(stock, (audit.BASE,), wanted)
        removed = [checked_title(stock, originals.get(k), esp, base.get(k), texts, k[1]) for k in sorted(wanted)]
        artifacts = {ww.BASE_ESP: strip(esp), BASE_ARCHIVE: ba2}
        active = {}
        for module in sorted(modules):
            owner = audit.MODULES[module]
            if owner not in installed:
                raise ValueError(f"missing DLC master: {owner}")
            for name, digest in PACKAGES[module].items():
                blob = pinned(modules[module] / name, digest)
                artifacts[name] = blob
                if name.endswith(".esp"):
                    _, meta, _ = poc.record(blob, 0, b"TES4")
                    deps = [meta[v:e-1].decode("ascii") for tag, _, v, e in br.fields(meta) if tag == b"MAST"]
                    if deps != [*graph[owner]["masters"], owner] or pilot.index_records(blob, (*deps, name), wanted):
                        raise ValueError("unexpected DLC plugin dependencies or override")
                    order.append(name)
                else:
                    active[owner] = tables(blob, owner)
        intersections = []
        observed = set()
        for owner in order[1:1 + len(installed)]:
            master = mapped(owner)
            records = pilot.index_records(master, (*graph[owner]["masters"], owner), base)
            for key, rec in sorted(records.items()):
                form = key[1]
                if rec[1] != base[key][1]:
                    raise ValueError("overlap signature mismatch")
                row = {"module": owner, "form": f"{form:08X}", "signature": rec[1].decode(),
                       "removed_from_base": key in wanted}
                if key in wanted:
                    expected = vault.OWNER if key == vault.MENU else pilot.OWNER
                    if owner != expected or int.from_bytes(rec[2][:4], "little") & 0x20:
                        raise ValueError("unreviewed override of excluded form")
                    observed.add(key)
                    raw = pilot.payload(master, rec)
                    links = [raw[v:e] for tag, _, v, e in br.fields(raw) if tag == b"LNAM"]
                    if key == vault.MENU and (len(links) != 10 or len(set(links)) != 10):
                        raise ValueError("unexpected Vault list")
                    row.update(lnam_count=len(links), official_payload_sha256=sha(raw))
                    if owner in active:
                        titles = pilot.resolved_full(raw, rec[1], active[owner])
                        if titles != pilot.inline_full(pilot.payload(esp, base[key])):
                            raise ValueError(f"DLC FULL differs from reviewed Base title {form:08X}")
                        row["dlc_full_verified"] = True
                else:
                    row.update(review_overlap(esp, base[key], master, rec))
                intersections.append(row)
        expected = {k for k in wanted if (vault.OWNER if k == vault.MENU else pilot.OWNER) in installed}
        if observed != expected:
            raise ValueError("missing reviewed DLC override")
        for row in removed:
            key = (audit.BASE, int(row["form"], 16))
            owner = vault.OWNER if key == vault.MENU else pilot.OWNER
            row["expected_winner"] = owner if key in observed else audit.BASE
            row["table_source"] = ("base_ba2" if key not in observed else
                                   "localized_dlc_ba2" if owner in active else "official_dlc")
        if candidate:
            if sha(artifacts[ww.BASE_ESP]) != phase54.SAFE_ESP_SHA:
                raise ValueError("candidate Base differs from Phase 4.3.2.1")
            artifacts, order = candidate_names(artifacts, order)
        plan = {"status": "pc_workshop_candidate" if candidate else "experimental_pc_no_compat", "official_inputs": graph,
                "base_source_sha256": pilot.BASE_ESP_SHA, "candidate_order": order,
                "full_six_dlc_scan": set(installed) == set(audit.MODULES.values()),
                "excluded": removed, "base_intersections": intersections,
                "artifact_sha256": pilot.hashes(artifacts)}
        digest = plan["plan_sha256"] = sha(pilot.json_bytes(plan))
        if approved is not None and approved != digest:
            raise ValueError("plan hash mismatch")
        return plan, artifacts if approved is not None else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("plan", "build"))
    for name in ("data", "base-dir", "audit", "profile", *PACKAGES):
        p.add_argument("--" + name, type=Path, required=name in ("data", "base-dir"))
    p.add_argument("--candidate", action="store_true")
    p.add_argument("--approve-plan")
    p.add_argument("--run", default="first")
    args = p.parse_args()
    if (args.action == "build") != (args.approve_plan is not None):
        p.error("only build requires --approve-plan")

    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig")) if path else None
    try:
        modules = {k: getattr(args, k) for k in PACKAGES if getattr(args, k)}
        plan, files = prepare(args.data, args.base_dir, modules, audited=read(args.audit),
                              profile=read(args.profile), approved=args.approve_plan, candidate=args.candidate)
        if files is None:
            print(pilot.json_bytes(plan).decode("ascii"), end="")
        else:
            print(ww.save_private(plan, files, args.run, "workshop" if args.candidate else "safe-base"))
    except (KeyError, ValueError, OSError, IndexError, struct.error, zlib.error) as exc:
        p.exit(1, f"Phase 4.3.2.1 stopped: {exc}\n")


if __name__ == "__main__":
    main()
