"""H3 private CK package. Keep the tested H2 loader and restore localized UI in both BA2s."""
import argparse
import io
import json
import os
from pathlib import Path
import struct

from tools import base_assets, current_package, h3_text, h3_ui, integrated070 as rc1
from tools import perk_archives, perks070, phase4_audit as audit, phase4326, phase511, phase54 as pkg, ui_swf
from tools import ps4_diagnostics as control, unified_archive as ua
from tools.phase12_inputs import parse_tables, sha
from tools.run_profile import child, directory, regular, require

H2 = "ps4-minimal-h2"
H3 = "ps4-minimal-h3"
UNIFIED = "unified070-u27a-all1"
DATA = "ck/Data/"
PINS = {pkg.ARCHIVE: rc1.PC, pkg.PLAYSTATION_ARCHIVE: rc1.PS}
MENUS = {control.LOAD, control.HUD}
COUNTS = {audit.BASE: 123645, ua.OWNER: 619}


def restored(h2, unified, rc3):
    """Recover each platform's two original menus with their own path headers."""
    rows, members = ua.decode(unified)
    rc_rows, rc_members = ua.decode(rc3)
    _, source = ua.decode(h2)
    extra = {name for owner in perks070.SCOPE for name, kind in audit.table_names(owner).items()
             if kind in perk_archives.KINDS}
    require(not MENUS.intersection(source) and rc_members.keys() == source.keys() | {control.HUD}
            and members.keys() | extra == source.keys() | MENUS
            and members.keys().isdisjoint(extra), "unexpected H2, rc3 or Unified member set")
    require(all(v == rc_members[k] and (k in extra or v == members[k]) for k, v in source.items()),
            "unexpected H2 archive delta")
    # Check decoded SWF tags. Recompressing an older build may use a different zlib.
    hud = rc_members[control.HUD]
    restored_glow = rc1.glow(hud, rc1.STRONG, rc1.sub.OUTLINE)
    require(ui_swf.movie_data(restored_glow) == ui_swf.movie_data(members[control.HUD]),
            "unexpected rc3 HUD delta")
    members.update(rc_members)
    added_rows = ((i, r) for i, r in enumerate(rc_rows) if r[0] in extra)
    headers = list(base_assets.directory_headers(io.BytesIO(rc3), added_rows))
    return rows, headers, members


def verify_text(before, after, references):
    """Independently account for each decoded value, including unreviewed English DLC rows."""
    allowed, reviewed = {}, {}
    for owner, rows in references.items():
        slots = set()
        for row in rows:
            kind, sid = row["kind"], int(row["id"], 16)
            slots.add((kind, sid))
            if row["policy"] == "rc3" and row["form_owner"] == audit.BASE:
                key = owner, audit.BASE, row["local_id"], row["field"]
                allowed[kind, sid] = perks070.RC3_TEXT[key].encode()
        reviewed[owner] = slots
    counts = {}
    for owner in (*COUNTS, *perks070.SCOPE):
        names = audit.table_names(owner)
        if owner in perks070.SCOPE:
            names = {k: v for k, v in names.items() if v in perk_archives.KINDS}
        old, new = [parse_tables({kind: data[name] for name, kind in names.items()}) for data in (before, after)]
        counts[owner] = sum(map(len, new.values()))
        if owner in COUNTS:
            require(counts[owner] == COUNTS[owner], f"unexpected table count for {owner}")
        for kind, values in old.items():
            require(values.keys() == new[kind].keys(), f"changed StringIDs in {owner} {kind}")
            for sid, original in values.items():
                expected = original
                if owner == audit.BASE and (kind, sid) in allowed:
                    expected = allowed[kind, sid]
                elif b"V" in original and (owner in COUNTS or (kind, sid) in reviewed[owner]):
                    text = phase511.stock_text(original)
                    expected = h3_text.normalize(text).encode("utf-8" if text.encode() == original else "cp1252")
                require(new[kind][sid] == expected, f"unexpected text in {owner} {kind} {sid:08X}")
    return counts


def archive(h2, unified, rc3, references):
    rows, headers, members = restored(h2, unified, rc3)
    before = members.copy()
    ui = h3_ui.patch_ui(members)
    changes = h3_text.patch_tables(members, references=references)
    permitted = {pkg.MAIN, base_assets.UI, *MENUS}
    permitted.update(name for owner in (*COUNTS, *perks070.SCOPE) for name in audit.table_names(owner))
    require(before.keys() == members.keys() and all(members[k] == v for k, v in before.items()
                                                    if k not in permitted), "unrelated member changed")
    packed = base_assets.pack(io.BytesIO(unified), list(enumerate(rows)), members, extra_headers=headers)
    actual_rows, decoded = ua.decode(packed)
    order = [r[0] for r in rows] + [name for name, _ in headers]
    require(decoded == members and order == [r[0] for r in actual_rows], "BA2 readback mismatch")
    # Inspect both named placements on the final HUD. Never recolor the subtitle fill.
    rc1.glow(decoded[control.HUD], rc1.STRONG, rc1.STRONG)
    counts = verify_text(before, decoded, references)
    delta = {k.decode("ascii"): sha(v) for k, v in decoded.items() if k in MENUS or v != before[k]}
    return packed, dict(members=len(decoded), delta_from_h2=delta, ui=ui, string_ids=counts,
                        changed_strings=changes)


def products(parent):
    h2 = control.minimal_control(parent)
    phase4326.verify(directory(parent, H2), h2)
    pins = {Path(k).name: v for k, v in json.loads(h2["manifest.json"])["sha256"].items()}
    original = directory(directory(directory(parent, UNIFIED), "ck"), "Data")
    rc3_root = directory(parent, "perks070-rc3")
    rc3_data = directory(directory(rc3_root, "ck"), "Data")
    rc3 = json.loads(regular(rc3_root / "manifest.json").read_bytes())
    esp = h2[DATA + pkg.PLUGIN]
    require(control.variant_esp(esp) == esp, "expected H2 BobbyPin loader")
    files = {DATA + pkg.PLUGIN: esp}
    reports = {}
    for name, digest in PINS.items():
        key = DATA + name
        unified = regular(original / name).read_bytes()
        require(sha(unified) == digest, f"unexpected Unified input: {name}")
        prior = regular(rc3_data / name).read_bytes()
        require(sha(prior) == rc3["sha256"][key], f"changed rc3 input: {name}")
        files[key], reports[name] = archive(h2[key], unified, prior, rc3["fields"])
    require(reports[pkg.ARCHIVE]["changed_strings"] == reports[pkg.PLAYSTATION_ARCHIVE]["changed_strings"],
            "different text changes between platforms")

    def shared(blob):
        return {k: sha(v) for k, v in ua.decode(blob)[1].items()
                if k.startswith(b"strings/") or k == base_assets.UI}

    require(shared(files[DATA + pkg.ARCHIVE]) == shared(files[DATA + pkg.PLAYSTATION_ARCHIVE]),
            "different dictionaries or tables between platforms")
    report = dict(case="H3", source=H2, source_sha256=pins, unified_sha256=PINS, private=True,
                  runtime="NOT VERIFIED", retained=["MISC:0000000A"], archives=reports,
                  sha256={k: sha(v) for k, v in files.items()})
    files["manifest.json"] = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    return files


def check_current(build, expected, previous, *, installed=False):
    meta, current = current_package.read_current(directory(build, "current"))
    require(meta["package"] == H3 and current == expected and meta["previous"] == previous,
            "current package does not match verified H3")
    if installed:
        data = Path(os.environ.get("F4UA_DATA", pkg.DEFAULT_DATA))
        require(data.is_absolute() and data.name.lower() == "data" and not data.resolve().is_relative_to(
            build.resolve()), "unexpected installed Data path")
        data = directory(data.parent, data.name)
        receipt = json.loads(regular(directory(build, "profile-state") / "ck-installed.json").read_bytes())
        require(receipt["destination"] == str(data.resolve()), "wrong installation receipt")
        for name, blob in expected.items():
            require(receipt["sha256"].get(name) == sha(blob) and regular(data / name).read_bytes() == blob,
                    f"installed H3 mismatch: {name}")
        print("Installed files verified:", data)


def run(action):
    build = directory(pkg.ROOT, "build")
    parent = directory(build, "phase4")
    if action == "installed":
        # Compare the installation to the exact verified files. Do not rebuild or switch packages.
        root = directory(parent, H3)
        src = directory(directory(root, "ck"), "Data")
        files = {DATA + n: regular(src / n).read_bytes() for n in pkg.NAMES["ps5"]}
        files["manifest.json"] = regular(root / "manifest.json").read_bytes()
        report = json.loads(files["manifest.json"])
        require(report["case"] == "H3" and report["sha256"] == {
            k: sha(v) for k, v in files.items() if k.startswith(DATA)}, "changed H3 files")
        sums = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
        require(regular(root / "SHA256SUMS").read_bytes() == sums, "changed H3 manifest")
    else:
        files = products(parent)
        control.finish_control(parent, child(parent, H3), files, action)
    report = json.loads(files["manifest.json"])
    check_current(build, {Path(k).name: v for k, v in files.items() if k.startswith(DATA)},
                  report["source_sha256"], installed=action == "installed")
    for name, info in report["archives"].items():
        print(name, info["members"], "members,", len(info["changed_strings"]), "edited table entries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("build", "verify", "installed"))
    try:
        run(parser.parse_args().action)
    except (OSError, ValueError, TypeError, KeyError, IndexError, struct.error) as exc:
        parser.exit(1, f"H3 stopped: {exc}\n")
