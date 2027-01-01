"""RC2 and RC3. Overlay reviewed perk text on complete English tables, never plugin records."""
from collections import Counter, defaultdict
import io
import json
import mmap
import os
from pathlib import Path

from tools import base_assets, base_records as br, integrated070 as rc1, perk070_audit as ranks
from tools import perk_archives, phase4_audit as audit, phase42, phase43, phase4321, phase511
from tools import phase53, phase54, table_syntax, unified_archive as ua
from tools.integrated070 import require
from tools.phase12_inputs import ba2_directory, base_tables, file_sha, parse_tables, sha

RC1 = {
    phase54.PLUGIN: "cb4d7182f1af79c512dacc8fd8130531d24753896f612ce62ad260f3805c0124",
    phase54.ARCHIVE: "c20d129248788f8edf878fe864cd1c073d383c0b86bf309a1a1ec529b41678bf",
    phase54.PLAYSTATION_ARCHIVE: "dbe6dbbb3395ca285b06fd6c353cc1bd06297593761ff47628998c3c66f5d081",
    phase54.XBOX_ARCHIVE: "5726e9db49c9a988d7273361f9bd2a7cf8abafd9e0e1e0a0a22a5ab53496e8bb",
}
# Inherited records, inherited nonzero fields, added rank records.
SCOPE = {ranks.COAST: (26, 49, 8), ranks.NUKA: (16, 33, 7)}
WHISPERER = "eedf22f00212e104271a0277eb7988fb34e47b98bd29b05edf812c61d9d12713"


def slots(sig, raw):
    counts = Counter()
    for tag, _, _, _, kind, sid in br.localized(sig, raw):
        counts[tag] += 1
        if sid:
            yield (tag.decode("ascii"), counts[tag]), (kind, sid)


def base_bindings(master):
    result = {}
    for _, sig, detail, i, j in br.records(master, 0, len(master)):
        form = phase42.form_id(detail)
        if form not in rc1.DELEGATE:
            continue
        expected, name = rc1.DELEGATE[form]
        raw = br.payload(master, detail, i, j)
        names = [raw[a:b] for t, _, a, b in br.fields(raw) if t == b"EDID"]
        require(sig == expected and names == [name.encode() + b"\0"] and form not in result,
                f"unexpected base record {form:08X}")
        result[form] = dict(slots(sig, raw))
    require(result.keys() == rc1.DELEGATE.keys(), "incomplete Base bindings")
    return result


def consumers(master, owner, inherited, added):
    """Classify by FormID owner, while every StringID belongs to this file."""
    order = audit.dependencies(master, owner) + [owner]
    users = defaultdict(list)
    selected = {}
    for path, sig, detail, i, j in br.records(master, 0, len(master)):
        if sig not in br.SCHEMA or int.from_bytes(detail[:4], "little") & 32:
            continue
        key = origin, local = phase42.form_key(phase42.form_id(detail), order)
        raw = br.payload(master, detail, i, j)
        try:
            fields = dict(slots(sig, raw))
        except (ValueError, IndexError) as exc:
            raise ValueError(f"{owner} {sig!r} {origin}:{local:06X}: {exc}") from exc
        if (origin == audit.BASE and local in inherited) or (origin == owner and local in added):
            require(path and key not in selected, f"duplicate or ungrouped {key}")
            if origin == owner:
                require(sig == b"PERK" and set(fields) == {("FULL", 1), ("DESC", 1)},
                        f"unexpected new rank fields {key}")
            selected[key] = fields
        for field, pair in fields.items():
            users[pair].append((key, field))
    require(len(selected) == len(inherited) + len(added), f"incomplete rank selection {owner}")
    for key, fields in selected.items():
        for field, pair in fields.items():
            require(all(other in selected and slot == field for other, slot in users[pair]),
                    f"shared StringID outside reviewed scope {owner} {pair}")
    return selected


def translate(owner, selected, parents, bindings, english, ukrainian, base_en, base_ua):
    merged = {kind: english[kind].copy() for kind in perk_archives.KINDS}
    changes, rows = {}, []
    for (origin, local), fields in sorted(selected.items()):
        inherited = origin == audit.BASE
        if inherited:
            require(bindings[local] == fields, f"changed Base field identity {local:08X}")
        for (tag, occurrence), (kind, sid) in fields.items():
            require(kind in merged and sid in english[kind] and sid in ukrainian[kind],
                    f"missing localized ID {owner} {kind} {sid:08X}")
            source, value = english[kind][sid], ukrainian[kind][sid]
            policy = "dlc"
            if inherited:
                require(source == base_en[kind][sid], f"changed Base source {local:08X} {tag}")
                value = base_ua[kind][sid]
                policy = "base"
            elif tag == "FULL":
                # Harmonize only with this rank's verified predecessor, never an unrelated equal ID.
                parent_kind, parent_sid = bindings[parents[local]][("FULL", 1)]
                if source == base_en[parent_kind][parent_sid]:
                    value = base_ua[parent_kind][parent_sid]
                    policy = "parent"
            require(value.strip() and value != source, f"missing translation {owner} {kind} {sid:08X}")
            table_syntax.check_field(phase511.stock_text(source), value.decode("utf-8"))
            require(changes.setdefault((kind, sid), value) == value, f"conflicting translations {owner} {sid:08X}")
            merged[kind][sid] = value
            rows.append({"form_owner": origin, "local_id": f"{local:06X}", "field": tag,
                         "occurrence": occurrence, "kind": kind, "id": f"{sid:08X}", "policy": policy,
                         "reconciled": value != ukrainian[kind][sid], "sha256": sha(value)})
    output = {k: base_assets.encode_table(k, v) for k, v in sorted(merged.items())}
    for kind, values in parse_tables(output).items():
        require(values.keys() == english[kind].keys() and all(
            value == changes.get((kind, key), english[kind][key]) for key, value in values.items()),
            "unexpected table changes")
    return output, rows


def convert(master, owner, bindings, english, ukrainian, base_en, base_ua):
    inherited = ranks.inspect(master, owner)
    parents = {target: form for form, (dlc, target) in ranks.NEXT.items() if dlc == owner}
    require((len(inherited), sum(len(r["text_ids"]) for r in inherited.values()), len(parents)) == SCOPE[owner],
            f"unexpected perk scope {owner}")
    selected = consumers(master, owner, inherited, parents)
    output, rows = translate(owner, selected, parents, bindings, english, ukrainian, base_en, base_ua)
    if owner == ranks.NUKA:
        hit = [r for r in rows if r["form_owner"] == audit.BASE and r["local_id"] == "1D248A"
               and r["field"] == "FULL" and r["kind"] == ".strings" and r["id"] == "00031954"]
        require(len(hit) == 1 and hit[0]["sha256"] == WHISPERER, "Wasteland Whisperer name regression")
    return output, rows, set(inherited)


def header_ids(stream, names):
    rows = list(ba2_directory(stream))
    selected = [(i, row) for i, row in enumerate(rows) if row[0] in names]
    return {name: header[:12] for name, header in base_assets.directory_headers(stream, selected)}


def verified_inputs(report, graph, owner, raw_en, raw_ua):
    """Authenticate complete sources. Only selected IDs need an F4UA mapping."""
    module = report["modules"][owner]
    require(report["status"] == "audit_only_not_build_approval" and report["base_matches_pinned"]
            and report["masters"] == graph and report["f4ua_sha256"] == phase42.ARCHIVE_SHA
            and module["english_sha256"] == phase42.hashes(raw_en)
            and module["f4ua_sha256"] == phase42.hashes(raw_ua), f"source drift: {owner}")
    en, uk = parse_tables(raw_en), parse_tables(raw_ua)
    require({k: (sha(raw_ua[k]), len(uk[k])) for k in uk} == phase43.inventory(owner)
            and en.keys() == uk.keys(), f"unverified F4UA inventory: {owner}")
    # Nonselected entries, including EN-only IDs, come from the installed English tables.
    return en, uk


def prepare(build, general, data, report, archive, tar):
    files = audit.index_data(data)
    graph = audit.master_graph(files, SCOPE)
    pinned = json.loads((build / "profiles/full.json").read_text(encoding="utf-8-sig"))["masters"]
    require(all(pinned[name] == info for name, info in graph.items()), "full runtime master mismatch")
    require(file_sha(archive) == phase42.ARCHIVE_SHA, "unreviewed F4UA source")
    raw_base, _ = base_tables(files["fallout4 - interface.ba2"], archive, tar)
    require(phase42.hashes(raw_base) == phase42.ENGLISH_SHA, "Base table drift")
    base_en = parse_tables(raw_base)
    base_ua = phase4321.tables(general, audit.BASE)
    with files[audit.BASE.casefold()].open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as master:
        require(sha(master) == phase42.MASTER_SHA, "Base master changed")
        bindings = base_bindings(master)
    additions, references, headers, found = {}, {}, {}, set()
    for owner in SCOPE:
        raw_en, origins = audit.english_tables(files, owner)
        raw_ua = audit.translated_tables(archive, tar, owner)
        en, uk = verified_inputs(report, graph, owner, raw_en, raw_ua)
        with files[owner.casefold()].open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as master:
            require(sha(master) == graph[owner]["sha256"], "DLC master changed")
            tables, rows, keys = convert(master, owner, bindings, en, uk, base_en, base_ua)
        require(not found & keys, "ambiguous DLC ownership")
        found.update(keys)
        additions[owner] = tables
        references[owner] = rows
        for name, kind in audit.table_names(owner).items():
            if kind in tables:
                with files[origins[kind].casefold()].open("rb") as source:
                    headers.update(header_ids(source, {name}))
    require(found == rc1.DELEGATE.keys() and len(headers) == 4, "incomplete perk review")
    return additions, references, headers


def verify_fields(candidate, references):
    require(references.keys() == SCOPE.keys(), "unexpected table owners")
    members = ua.decode(candidate)[1]
    for owner, rows in references.items():
        _, inherited, added = SCOPE[owner]
        require(len(rows) == inherited + 2 * added, f"unexpected field count {owner}")
        tables = parse_tables({kind: members[name] for name, kind in audit.table_names(owner).items()
                               if kind in perk_archives.KINDS})
        seen = set()
        for row in rows:
            slot = row["form_owner"], row["local_id"], row["field"], row["occurrence"]
            value = tables[row["kind"]][int(row["id"], 16)]
            require(slot not in seen and sha(value) == row["sha256"], f"field mismatch {owner} {slot}")
            seen.add(slot)


def check_delta(original, candidate):
    require(sha(original) == RC1[phase54.ARCHIVE], "unexpected rc1 archive")
    old, new = (ua.decode(b)[1] for b in (original, candidate))
    expected = {name for owner in SCOPE for name, kind in audit.table_names(owner).items()
                if kind in perk_archives.KINDS}
    require(new.keys() == old.keys() | expected and all(new[k] == v for k, v in old.items()),
            "unexpected PC member delta")
    key = b"strings/dlcnukaworld_en.strings"
    table = parse_tables({".strings": new[key]})[".strings"]
    require(sha(table.get(0x31954, b"")) == WHISPERER, "Wasteland Whisperer readback failed")


def augment(blob, additions, headers):
    result = perk_archives.append(blob, additions)
    require(header_ids(io.BytesIO(result), headers) == headers, "DLC directory hashes differ from stock")
    return result


def sources(build):
    data = Path(os.environ.get("F4UA_PERK_DATA", build / "runtime/full/Data"))
    archive = Path(os.environ.get("F4UA_ARCHIVE", phase54.ROOT.parent / "F4UA.7z"))
    return data, archive, os.environ.get("F4UA_TAR", "tar")


RC2_PS = "d6f981069b8dd1bbaa8cda4d9b773c38af3721d322c67d1fd70036018505f0b3"
# Table owner, record owner, local FormID, field. Resolve StringIDs from audited bindings.
RC3_TEXT = {
    (ranks.COAST, audit.BASE, "1D2483", "DESC"):
        "Розбираючи зброю та броню, ви можете отримати рідкісні компоненти, як-от "
        "електросхеми, ядерний матеріал та оптоволокно. Предмети з позначеними "
        "компонентами підсвічуються.",
    (ranks.NUKA, ranks.NUKA, "028A23", "DESC"):
        "Стріляючи від стегна з будь-якої вогнепальної зброї, ви завдаєте більше шкоди.",
    (ranks.NUKA, audit.BASE, "0207D1", "FULL"): "V.A.N.S.",
    (ranks.NUKA, ranks.NUKA, "0296C0", "FULL"): "V.A.N.S.",
}


def correct_text(additions, references):
    corrected, reviewed = {}, {}
    seen = set()
    for owner, raw in additions.items():
        tables = parse_tables(raw)
        changes = {}
        reviewed[owner] = []
        for original in references[owner]:
            row = original.copy()
            reviewed[owner].append(row)
            key = owner, row["form_owner"], row["local_id"], row["field"]
            if key not in RC3_TEXT:
                continue
            kind, sid = row["kind"], int(row["id"], 16)
            require(key not in seen and row["occurrence"] == 1 and
                    kind == (".strings" if key[-1] == "FULL" else ".dlstrings"),
                    f"ambiguous correction {key}")
            seen.add(key)
            old = tables[kind][sid]
            require(sha(old) == row["sha256"], f"unexpected rc2 value {key}")
            value = RC3_TEXT[key]
            table_syntax.check_field(old.decode("utf-8"), value)
            encoded = value.encode("utf-8")
            require(changes.setdefault((kind, sid), encoded) == encoded, "shared correction mismatch")
            row["rc2_reconciled"] = row.pop("reconciled")
            row.update(policy="rc3", previous_sha256=sha(old), sha256=sha(encoded))
        for row in reviewed[owner]:
            if (row["kind"], int(row["id"], 16)) in changes:
                require(row["policy"] == "rc3", "correction affects another perk")
        corrected[owner] = raw.copy()
        for kind in {kind for kind, _ in changes}:
            values = tables[kind].copy()
            values.update({sid: value for (k, sid), value in changes.items() if k == kind})
            corrected[owner][kind] = base_assets.encode_table(kind, values)
    require(seen == RC3_TEXT.keys(), "missing rc3 correction")
    return corrected, reviewed


def products(base, build, platform, archive2, *, rc3=False):
    payload = {name: phase53.checked(base / name, RC1[name]) for name in phase54.NAMES["pc"]}
    ua.verify_base(payload[phase54.PLUGIN])
    report_path = build / "artifacts/inputs/perks070-audit.json"
    report_bytes = report_path.read_bytes()
    report = json.loads(report_bytes.decode("utf-8-sig"))
    data, archive, tar = sources(build)
    general = payload[phase54.ARCHIVE]
    additions, references, headers = prepare(build, general, data, report, archive, tar)
    if rc3:
        require(platform == "all", "rc3 requires the PlayStation control")
        ps = phase53.checked(base / phase54.PLAYSTATION_ARCHIVE, RC1[phase54.PLAYSTATION_ARCHIVE])
        require(sha(augment(ps, additions, headers)) == RC2_PS, "rc2 PlayStation control mismatch")
        additions, references = correct_text(additions, references)
    payload[phase54.ARCHIVE] = augment(general, additions, headers)
    check_delta(general, payload[phase54.ARCHIVE])
    if platform == "all":
        require(archive2 and archive2.is_absolute(), "all requires absolute --archive2")
        ps = phase53.checked(base / phase54.PLAYSTATION_ARCHIVE, RC1[phase54.PLAYSTATION_ARCHIVE])
        xbox = phase53.checked(base / phase54.XBOX_ARCHIVE, RC1[phase54.XBOX_ARCHIVE])
        require(ua.decode(xbox)[1] == ua.decode(general)[1], "unexpected rc1 Xbox contents")
        require(phase4321.tables(ps, audit.BASE) == phase4321.tables(general, audit.BASE), "different PS Base text")
        payload[phase54.PLAYSTATION_ARCHIVE] = augment(ps, additions, headers)
        xbox = phase54.build_xbox_archive(payload[phase54.ARCHIVE], archive2)
        require(ua.decode(xbox)[1] == ua.decode(payload[phase54.ARCHIVE])[1] and
                header_ids(io.BytesIO(xbox), headers) == headers, "Xbox readback mismatch")
        payload[phase54.XBOX_ARCHIVE] = xbox
    for name, blob in payload.items():
        if name != phase54.PLUGIN:
            verify_fields(blob, references)
    files = {"ck/Data/" + name: data for name, data in payload.items()}
    files["pc/F4UA-Perks-0.7.0.zip"] = phase54.mod_manager_zip(payload)
    manifest = {"candidate": "0.7.0-rc3" if rc3 else "0.7.0-rc2", "private": True, "runtime": "unverified",
                "sources": RC1, "audit_sha256": sha(report_bytes), "locale": "en",
                "fields": references, "sha256": {n: sha(blob) for n, blob in files.items()}}
    if rc3:
        manifest["rc2_ps_sha256"] = RC2_PS
    files["manifest.json"] = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    return files


def catalogue(master, owner):
    order = audit.dependencies(master, owner) + [owner]
    records = []
    for _, sig, detail, start, end in br.records(master, 0, len(master)):
        if sig != b"PERK" or int.from_bytes(detail[:4], "little") & 32:
            continue
        origin, local = phase42.form_key(phase42.form_id(detail), order)
        raw = br.payload(master, detail, start, end)
        fields = [[tag, n, kind, f"{sid:08X}"] for (tag, n), (kind, sid) in slots(sig, raw)]
        records.append({"form_owner": origin, "local_id": f"{local:06X}", "fields": fields})
    return records


def audit_sources():
    """Read all six DLCs for inventory. Bind only the two reviewed modules for delivery."""
    from tools.run_profile import directory, child, regular
    build = directory(phase54.ROOT, "build")
    data, archive, tar = sources(build)
    report = audit.audit(data, archive, tar, ("coast", "nukaworld"))
    files = audit.index_data(data)
    pinned = json.loads(regular(child(directory(build, "profiles"), "full.json")).read_text(
        encoding="utf-8-sig"))["masters"]
    graph = audit.master_graph(files, audit.MODULES.values())
    require(graph == pinned and report["base_matches_pinned"], "unverified full master set")
    report["perk_inventory"] = {}
    for owner in audit.MODULES.values():
        with files[owner.casefold()].open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as master:
            require(sha(master) == graph[owner]["sha256"], f"changed master {owner}")
            report["perk_inventory"][owner] = catalogue(master, owner)
    dest = child(directory(directory(build, "artifacts"), "inputs", create=True), "perks070-audit.json")
    payload = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    if dest.exists():
        require(regular(dest).read_bytes() == payload, "different existing perk audit, preserve and review")
    else:
        with dest.open("xb") as stream:
            stream.write(payload)
    print(dest, sha(payload))
    print("PERK records by table owner:", {k: len(v) for k, v in report["perk_inventory"].items()})


if __name__ == "__main__":
    audit_sources()
