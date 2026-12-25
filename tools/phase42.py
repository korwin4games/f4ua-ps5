"""Phase 4.2: pinned-input Wasteland Workshop review and restricted inline pilot.

No installation, packaging, or publication. Build only after the operator has
reviewed the exact deterministic plan. Held records are NOT localized by this
pilot; it is not a complete DLC release or a fix for inherited base conflicts.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
import mmap
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zlib

from tools import base_records as br, phase4_audit as audit, poc, table_syntax
from tools.phase12 import ARCHIVE_SHA, ENGLISH_SHA, MASTER_SHA, ROOT
from tools.phase12_inputs import base_tables, file_sha, parse_tables, sha
from tools.phase12_records import inline_header, pack_record, plugin_header
from tools.tables import KINDS

OWNER = audit.MODULES["workshop01"]
MASTERS = (audit.BASE, OWNER)
PILOT = "F4UAWastelandPilot.esp"
PILOT_MASTER_SHA = "9e645faa8620b5e2dd642ef9a3d9415c8e441e0dc4387af5ba597c8a85aa99b0"
BASE_ESP_SHA = "5708d73877645ad9f592aafd9f1805a215600e9504896585ef46d18d2e6fdb28"
UA_SHA = {
    ".strings": "92d1c1849352b905c9b680ee2ef8ad38f27331b805fb1e7cb6d91d288feed566",
    ".dlstrings": "35f6481afdf7ce0108285b067b0fcdcb604c58de1f8191c8dfd9635436e6af75",
    ".ilstrings": "2956d7cd861a7547403d7b9b1095e0df16b171dda4ac14e1978a0261a1b741bf",
}
EXPECTED_COUNTS = {".strings": 559, ".dlstrings": 56, ".ilstrings": 4}
EXPECTED_RECORDS, EXPECTED_BASE_OWNED, EXPECTED_CHANGED = 1463, 15, 618
# These are observations from the author's Phase 4.1 review, not delivery rules.
UNMAPPED = {
    (".strings", 0x29F90): (0x1A90C4, b"FURN", b"FULL"),
    (".strings", 0x2B63B): (0x1A90C4, b"FURN", b"ATTX"),
    (".strings", 0x34577): (0x22B18C, b"WEAP", b"FULL"),
    (".ilstrings", 0x2B5ED): (0x6951D, b"INFO", b"NAM1"),
    (".ilstrings", 0x2BA4A): (0x6951E, b"INFO", b"NAM1"),
}
CUES = {(".ilstrings", 0x117): 0x01000A3C, (".ilstrings", 0x1BF): 0x01000A3E}
BASE_OVERLAPS = {0x245AA7, 0x245AA8, 0x249E4B, 0x249E4C}
# Deliberately exclude worldspace, cells, reference, quest, dialogue, actor,
# perk and structural parents from the first inline test. No VMAD is copied.
SAFE_SIGS = frozenset(b"ACTI ALCH AMMO ARMO BOOK CONT DOOR FLOR FLST FURN KYWD LCTN LIGH MISC MSTT OMOD SCOL STAT WEAP".split())


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("ascii")


def hashes(raw):
    return {kind: sha(value) for kind, value in raw.items()}


def form_id(detail):
    return int.from_bytes(detail[4:8], "little")


def form_key(form, owners):
    index = form >> 24
    if index >= len(owners) or not form & 0xFFFFFF:
        raise ValueError(f"invalid file-relative FormID {form:08X}")
    return owners[index], form & 0xFFFFFF


def index_records(data, owners, wanted=None):
    result, seen = {}, set()
    for path, sig, detail, start, stop in br.records(data, 0, len(data)):
        if sig == b"TES4":
            if start != poc.HEADER.size or path:
                raise ValueError("unexpected TES4")
            continue
        key = form_key(form_id(detail), owners)
        if not path or key in seen:
            raise ValueError(f"ambiguous record identity {key}")
        seen.add(key)
        if wanted is None or key in wanted:
            result[key] = (path, sig, detail, start, stop)
    return result


def inline_dependencies(data):
    detail, meta, _ = poc.record(data, 0, b"TES4")
    if int.from_bytes(detail[:4], "little") & (0x01 | 0x80 | 0x200):
        raise ValueError("expected regular inline base ESP")
    parts = [(tag, meta[v:e]) for tag, _, v, e in br.fields(meta)]
    if [v for tag, v in parts if tag == b"MAST"] != [b"Fallout4.esm\0"]:
        raise ValueError("unexpected base ESP master list")


def payload(data, rec):
    _, _, detail, start, stop = rec
    return br.payload(data, detail, start, stop)


def nontext_fields(raw, sig):
    # Only for auditing CONT/FLST (their single text tag is FULL).
    if sig not in (b"CONT", b"FLST"):
        raise ValueError("unreviewed overlap signature")
    return [(tag, raw[v:e]) for tag, _, v, e in br.fields(raw) if tag != b"FULL"]


def resolved_full(raw, sig, tables):
    return [tables[kind][sid] if sid else b"" for tag, _, _, _, kind, sid in br.localized(sig, raw)
            if tag == b"FULL"]


def inline_full(raw):
    values = [raw[v:e] for tag, _, v, e in br.fields(raw) if tag == b"FULL"]
    if any(not value.endswith(b"\0") or b"\0" in value[:-1] for value in values):
        raise ValueError("invalid inline FULL in base overlap")
    return [value[:-1] for value in values]


def difference_tags(before, after):
    def group(fields):
        result = defaultdict(list)
        for tag, value in fields:
            result[tag].append(value)
        return result
    a, b = group(before), group(after)
    return {"tags": sorted(tag.decode("ascii") for tag in a.keys() | b.keys() if a[tag] != b[tag]),
            "field_order_changed": [tag for tag, _ in before] != [tag for tag, _ in after]}


def format_issues(english, ukrainian):
    result = {}
    for kind in sorted(KINDS):
        if english[kind].keys() != ukrainian[kind].keys():
            raise ValueError(f"unmatched DLC StringIDs: {kind}")
        for key, source in english[kind].items():
            target = ukrainian[kind][key]
            before, after = source.decode("utf-8"), target.decode("utf-8")
            try:
                # Do not inherit base-game literal rules by numeric ID.
                table_syntax.check_field(before, after)
            except ValueError as exc:
                result[kind, key] = str(exc)
    return result


def classify(master, records, english, ukrainian, overlap_keys, *, owner=OWNER):
    """Map all recognized fields, withholding entire records on any uncertainty."""
    bad = format_issues(english, ukrainian)
    mapped = set()
    selected, review = {}, []
    for key, rec in records.items():
        path, sig, detail, _, _ = rec
        if sig not in br.SCHEMA or int.from_bytes(detail[:4], "little") & 0x20:
            continue
        raw = payload(master, rec)
        slots = br.localized(sig, raw)
        pairs = {(kind, sid) for _, _, _, _, kind, sid in slots if sid}
        for kind, sid in pairs:
            if sid not in english[kind]:
                raise ValueError(f"unresolved localized slot {form_id(detail):08X} {kind} {sid:08X}")
        mapped.update(pairs)
        if not any(english[k][sid] != ukrainian[k][sid] for k, sid in pairs):
            continue
        reasons = []
        if key[0] != owner:
            reasons.append("base_owned" if key[0] == audit.BASE else "dependency_owned")
        if key in overlap_keys:
            reasons.append("overlap")
        if len(path) != 1 or path[0][:8] != sig + bytes(4):
            reasons.append("nested_or_nonmatching_group")
        if sig not in SAFE_SIGS:
            reasons.append("signature_not_pilot")
        if any(tag == b"VMAD" for tag, *_ in br.fields(raw)):
            reasons.append("vmad")
        if pairs & bad.keys():
            reasons.append("format_review")
        if not reasons:
            selected[key] = rec
        occurrences = Counter()
        locations = []
        for tag, offset, _, _, kind, sid in slots:
            occurrence = occurrences[tag]
            occurrences[tag] += 1
            locations.append({"tag": tag.decode("ascii"), "occurrence": occurrence, "offset": offset,
                              "table": kind, "id": f"{sid:08X}", "format_issue": bad.get((kind, sid))})
        review.append({"form": f"{form_id(detail):08X}", "signature": sig.decode("ascii"),
                       "delivery": "inline_pilot" if not reasons else "held",
                       "reasons": reasons, "fields": locations})
    all_pairs = {(kind, sid) for kind in KINDS for sid in english[kind]}
    return selected, review, all_pairs - mapped, bad


def unmapped_report(missing, master, records, base, base_records, english, ukrainian, base_en, base_ua):
    if missing != UNMAPPED.keys():
        raise ValueError("unmapped ID set differs from the Phase 4.1 observation")
    results = []
    for (kind, sid), (form, sig, tag) in sorted(UNMAPPED.items()):
        rec = base_records.get((audit.BASE, form))
        if rec is None or rec[1] != sig:
            raise ValueError("unmapped ID base record not found")
        data = payload(base, rec)
        if not any(t == tag and k == kind and i == sid for t, _, _, _, k, i in br.localized(sig, data)):
            raise ValueError("unmapped ID base field differs")
        hits = [f"{form_id(r[2]):08X}" for r in records.values()
                if struct.pack("<I", sid) in payload(master, r)]
        same_en = english[kind][sid] == base_en[kind].get(sid)
        if hits or not same_en:
            raise ValueError(f"unmapped ID evidence changed {kind} {sid:08X}")
        results.append({"table": kind, "id": f"{sid:08X}", "base_form": f"{form:08X}",
                        "base_field": tag.decode("ascii"), "same_english": same_en,
                        "same_ukrainian": ukrainian[kind][sid] == base_ua[kind].get(sid),
                        "raw_reference_candidates": hits, "delivery": "held_not_proven_unused"})
    return results


def cue_report(bad, records, master, english, ukrainian):
    if set(bad) != CUES.keys():
        raise ValueError("format issue set differs from Phase 4.1 observation")
    result = []
    for (kind, sid), form in sorted(CUES.items()):
        rec = records.get(form_key(form, MASTERS))
        if rec is None or rec[1] != b"INFO":
            raise ValueError("cue INFO not found")
        slots = [slot for slot in br.localized(b"INFO", payload(master, rec)) if slot[0] == b"NAM1"]
        if not slots or slots[0][4:] != (kind, sid):
            raise ValueError("cue field changed")
        source, target = english[kind][sid].decode(), ukrainian[kind][sid].decode()
        a = table_syntax.projection(source, delivered=False)
        b = table_syntax.projection(target, delivered=True)
        if (not table_syntax.ANGLE.fullmatch(source) or not table_syntax.ANGLE.fullmatch(target)
                or a[:4] != b[:4] or a[4] != [source] or b[4] != [target]):
            raise ValueError("cue is not a plain angle-bracket display difference")
        result.append({"table": kind, "id": f"{sid:08X}", "form": f"{form:08X}",
                       "field": "NAM1[0]", "runtime_tokens_preserved": True,
                       "display_contract": [table_syntax.fingerprint(a[4]), table_syntax.fingerprint(b[4])],
                       "delivery": "held_pending_runtime_review"})
    return result


def header(count, masters=MASTERS):
    if not masters or masters[0] != audit.BASE or len(set(masters)) != len(masters):
        raise ValueError("invalid plugin master order")
    detail, parts = plugin_header(count)
    extra = []
    for name in masters[1:]:
        extra.extend([(b"MAST", name.encode("ascii") + bytes(1)), (b"DATA", bytes(8))])
    return pack_record(b"TES4", detail, [*parts[:-1], *extra, parts[-1]])


def build_plugin(master, selected, ukrainian, *, allowed_owners=(OWNER,), masters=MASTERS, plugin=PILOT):
    if not selected or any(key[0] not in allowed_owners for key in selected):
        raise ValueError("no eligible records or unexpected record owner")
    chunks, count, actual = [], 0, set()
    _, _, pos = poc.record(master, 0, b"TES4")
    while pos < len(master):
        detail, group, end = poc.record(master, pos, b"GRUP", group=True)
        body = []
        # Walk physical top groups, never merge equal group headers or copy a
        # structural parent. A selected record must be a direct child.
        for path, sig, hdr, start, stop in br.records(group, 0, len(group)):
            key = form_key(form_id(hdr), masters)
            if key not in selected:
                continue
            if path or key in actual or (detail,) != selected[key][0] or hdr != selected[key][2]:
                raise ValueError("selected record ancestry changed")
            rec = selected[key]
            raw = payload(master, rec)
            converted = br.inline_fields(raw, br.localized(sig, raw), ukrainian)
            body.append(poc.HEADER.pack(sig, len(converted), inline_header(hdr)) + converted)
            actual.add(key)
        if body:
            data = b"".join(body)
            chunks.append(poc.HEADER.pack(b"GRUP", len(data) + poc.HEADER.size, detail) + data)
            count += 1 + len(body)
        pos = end
    if actual != selected.keys():
        raise ValueError("not all selected forms emitted")
    candidate = header(count, masters) + b"".join(chunks)
    verified = verify_plugin(candidate, master, selected, ukrainian, allowed_owners=allowed_owners,
                             masters=masters, plugin=plugin)
    return candidate, verified


def physical_selection(data, owners, selected):
    """Describe selected forms in each physical top-level group, including splits."""
    _, _, pos = poc.record(data, 0, b"TES4")
    result = []
    while pos < len(data):
        detail, group, pos = poc.record(data, pos, b"GRUP", group=True)
        keys = [form_key(form_id(hdr), owners) for path, _, hdr, _, _ in br.records(group, 0, len(group))
                if not path and form_key(form_id(hdr), owners) in selected]
        if keys:
            result.append((detail, keys))
    return result


def verify_plugin(candidate, master, selected, ukrainian, *, allowed_owners=(OWNER,), masters=MASTERS, plugin=PILOT):
    from itertools import zip_longest
    _, _, pos = poc.record(candidate, 0, b"TES4")
    actual = index_records(candidate, (*masters, plugin))
    if list(actual) != list(selected):
        raise ValueError("candidate record set/order changed")
    # Verify every physical group and the generated dependency/header count.
    groups, off = 0, pos
    while off < len(candidate):
        _, _, off = poc.record(candidate, off, b"GRUP", group=True)
        groups += 1
    expected_groups = physical_selection(master, masters, selected)
    if (groups != len(expected_groups)
            or physical_selection(candidate, (*masters, plugin), selected) != expected_groups):
        raise ValueError("candidate physical groups changed")
    if candidate[:pos] != header(len(actual) + groups, masters):
        raise ValueError("candidate header/master order changed")
    intact = 0
    for key, rec in actual.items():
        original = selected[key]
        if (key[0] not in allowed_owners or rec[:2] != original[:2] or rec[2] != inline_header(original[2])
                or int.from_bytes(rec[2][:4], "little") & 0x20):
            raise ValueError("candidate identity or flags changed")
        before, after = payload(master, original), payload(candidate, rec)
        slots = {s: (kind, sid) for _, s, _, _, kind, sid in br.localized(rec[1], before)}
        for a, b in zip_longest(br.fields(before), br.fields(after)):
            if a is None or b is None or a[0] != b[0]:
                raise ValueError("candidate subrecord sequence changed")
            _, src, _, stop = a
            _, dst, val, end = b
            if src in slots:
                kind, sid = slots[src]
                expected = (ukrainian[kind][sid] if sid else b"") + b"\0"
                if after[val:end] != expected:
                    raise ValueError("candidate inline value changed")
            elif before[src:stop] != after[dst:end]:
                raise ValueError("candidate nontext bytes changed")
            else:
                intact += 1
    return {"overrides": len(actual), "groups": groups, "nontext_fields_verified": intact}


def verify_audit(audit_path, raw_en, raw_ua):
    report = json.loads(audit_path.read_text(encoding="utf-8-sig"))
    if (report.get("status") != "audit_only_not_build_approval"
            or report.get("f4ua_sha256") != ARCHIVE_SHA or not report.get("base_matches_pinned")
            or report.get("masters", {}).get(OWNER) != {"sha256": PILOT_MASTER_SHA, "masters": [audit.BASE]}):
        raise ValueError("Phase 4.1 audit identity/build differs")
    module = report.get("modules", {}).get(OWNER, {})
    if module.get("english_sha256") != hashes(raw_en) or module.get("f4ua_sha256") != hashes(raw_ua):
        raise ValueError("DLC table fingerprints differ from local audit")
    if hashes(raw_ua) != UA_SHA:
        raise ValueError("DLC translation differs from committed source inventory")


def prepare(data, archive, tar, audit_path, base_esp, *, approved_plan=None, extension=None):
    if extension is not None and approved_plan is not None:
        raise ValueError("extension must authorize its own plan")
    files = audit.index_data(data)
    if file_sha(archive) != ARCHIVE_SHA:
        raise ValueError("unreviewed source archive")
    raw_en, origins = audit.english_tables(files, OWNER)
    raw_ua = audit.translated_tables(archive, tar, OWNER)
    verify_audit(audit_path, raw_en, raw_ua)
    english, ukrainian = map(parse_tables, (raw_en, raw_ua))
    if ({k: len(v) for k, v in english.items()} != EXPECTED_COUNTS
            or any(english[k].keys() != ukrainian[k].keys() for k in KINDS)
            or sum(english[k][i] != ukrainian[k][i] for k in KINDS for i in english[k]) != EXPECTED_CHANGED):
        raise ValueError("unexpected pilot table counts")
    base_raw_en, base_raw_ua = base_tables(files["fallout4 - interface.ba2"], archive, tar)
    if hashes(base_raw_en) != ENGLISH_SHA:
        raise ValueError("unreviewed base English tables")
    base_en, base_ua = map(parse_tables, (base_raw_en, base_raw_ua))
    with ExitStack() as stack:
        def open_map(path):
            stream = stack.enter_context(path.open("rb"))
            return stack.enter_context(mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ))
        master = open_map(files[OWNER.casefold()])
        base = open_map(files[audit.BASE.casefold()])
        esp = open_map(base_esp)
        if (sha(master), sha(base), sha(esp)) != (PILOT_MASTER_SHA, MASTER_SHA, BASE_ESP_SHA):
            raise ValueError("unreviewed pilot master, base master, or base ESP")
        if audit.dependencies(master, OWNER) != [audit.BASE] or audit.dependencies(base, audit.BASE):
            raise ValueError("master dependency order differs")
        inline_dependencies(esp)
        source = index_records(master, MASTERS)
        if len(source) != EXPECTED_RECORDS or sum(k[0] == audit.BASE for k in source) != EXPECTED_BASE_OWNED:
            raise ValueError("pilot record counts differ")
        relevant = set(source)
        base_refs = index_records(base, (audit.BASE,), relevant | {(audit.BASE, v[0]) for v in UNMAPPED.values()})
        base_mod = index_records(esp, (audit.BASE, "F4UABase.esp"), relevant)
        if set(base_mod) != {(audit.BASE, form) for form in BASE_OVERLAPS}:
            raise ValueError("base ESP overlap set differs from Phase 4.1")
        overlaps = defaultdict(list)
        for key in base_mod:
            overlaps[key].append("F4UABase.esp")
        installed = {}
        for owner in audit.MODULES.values():
            if owner == OWNER or owner.casefold() not in files:
                continue
            other = open_map(files[owner.casefold()])
            deps = audit.dependencies(other, owner)
            if any(dep.casefold() not in files for dep in deps):
                raise ValueError(f"missing installed master dependency {owner}")
            installed[owner] = {"sha256": sha(other), "masters": deps}
            for key in index_records(other, (*deps, owner), relevant):
                overlaps[key].append(owner)
        selected, review, unmapped, bad = classify(master, source, english, ukrainian, overlaps)
        missing = unmapped_report(unmapped, master, source, base, base_refs, english, ukrainian, base_en, base_ua)
        cues = cue_report(bad, source, master, english, ukrainian)
        conflicts = []
        for key, owners in sorted(overlaps.items()):
            rec = source[key]
            row = {"form_owner": key[0], "object_id": f"{key[1]:06X}", "signature": rec[1].decode(),
                   "other_sources": owners, "delivery": "held"}
            if key in base_mod:
                sig = rec[1]
                if base_refs[key][1] != sig or base_mod[key][1] != sig:
                    raise ValueError("overlap record signature differs")
                stock_raw = payload(base, base_refs[key])
                mod_raw = payload(esp, base_mod[key])
                dlc_raw = payload(master, rec)
                stock = nontext_fields(stock_raw, sig)
                mod = nontext_fields(mod_raw, sig)
                dlc = nontext_fields(dlc_raw, sig)
                row.update(base_esp_vs_base=difference_tags(stock, mod),
                           dlc_vs_base_esp=difference_tags(mod, dlc),
                           base_esp_full_matches_dlc_ukrainian=inline_full(mod_raw) == resolved_full(dlc_raw, sig, ukrainian),
                           base_esp_full_matches_source_ukrainian=inline_full(mod_raw) == resolved_full(stock_raw, sig, base_ua),
                           dlc_record_flags_match_base_esp=inline_header(rec[2])[:4] == inline_header(base_mod[key][2])[:4])
            conflicts.append(row)
        plan = {"status": "restricted_pilot_only_not_release", "master": OWNER, "masters": list(MASTERS),
                "input_hashes": {"source": ARCHIVE_SHA, "master": PILOT_MASTER_SHA, "base_master": MASTER_SHA,
                                 "base_esp": BASE_ESP_SHA, "english": hashes(raw_en), "ukrainian": hashes(raw_ua)},
                "english_archive": origins, "other_installed_official_masters": installed,
                "base_conflicts_inherited_not_repaired": True, "overlaps": conflicts,
                "unmapped": missing, "cue_review": cues, "record_review": review,
                "selected_records": len(selected), "held_changed_records": len(review) - len(selected)}
        digest = sha(json_bytes(plan))
        plan["plan_sha256"] = digest
        if extension is not None:
            return extension(plan, files=files, master=master, base=base, esp=esp,
                             source=source, selected=selected, english=english, ukrainian=ukrainian,
                             base_refs=base_refs, base_mod=base_mod, overlaps=overlaps,
                             raw_en=raw_en)
        if approved_plan is None:
            return plan, None
        if approved_plan != digest:
            raise ValueError("plan hash mismatch; rerun and review plan before building")
        candidate, verified = build_plugin(master, selected, ukrainian)
        plan["readback"] = {**verified, "sha256": sha(candidate)}
        return plan, candidate


def save_candidate(plan, candidate, run):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run):
        raise ValueError("invalid run name")
    root = ROOT / "build/phase4"
    if root.resolve() != root.absolute():
        raise ValueError("unsafe build directory symlink")
    root.mkdir(parents=True, exist_ok=True)
    destination = root / ("pilot-" + run)
    if destination.exists() or destination.is_symlink():
        raise ValueError("pilot output already exists; choose another run name")
    tmp = Path(tempfile.mkdtemp(prefix=".pilot-", dir=root))
    try:
        (tmp / PILOT).write_bytes(candidate)
        (tmp / "plan.json").write_bytes(json_bytes(plan))
        if file_sha(tmp / PILOT) != plan["readback"]["sha256"]:
            raise ValueError("candidate disk readback failed")
        tmp.rename(destination)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "build"))
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--archive", type=Path, default=Path(os.environ.get("F4UA_ARCHIVE", ROOT.parent / "F4UA.7z")))
    parser.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"))
    parser.add_argument("--audit", required=True, type=Path, help="private Phase 4.1 audit.json")
    parser.add_argument("--base-esp", type=Path, help="known 0.6.6 ESP (default: Data/F4UABase.esp)")
    parser.add_argument("--approve-plan", help="exact plan_sha256 after human review (build only)")
    parser.add_argument("--run", default="first", help="new private build/phase4/pilot-RUN directory")
    args = parser.parse_args()
    if (args.action == "build") != bool(args.approve_plan):
        parser.error("build requires --approve-plan; plan does not accept it")
    try:
        plan, candidate = prepare(args.data, args.archive, args.tar, args.audit,
                                  args.base_esp or args.data / "F4UABase.esp", approved_plan=args.approve_plan)
        if candidate is not None:
            print(save_candidate(plan, candidate, args.run))
        else:
            print(json_bytes(plan).decode("ascii"), end="")
    except (KeyError, OSError, ValueError, IndexError, struct.error, zlib.error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Phase 4.2 stopped: {exc}\n")


if __name__ == "__main__":
    main()
