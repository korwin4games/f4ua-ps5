"""Build private PS4-edition A/B controls from 0.6.6 or Unified rc3. No game installation."""
import argparse
import io
import json
from itertools import zip_longest
from pathlib import Path
import re
import shutil
import struct
import tempfile

from tools import base_assets, base_records, phase42, phase53, phase54, phase542_fonts, phase542_subtitles
from tools import phase4326, poc, unified_archive, ui_swf
from tools.phase12_inputs import sha
from tools.phase12_records import pack_record, plugin_header
from tools.run_profile import child, directory, regular, require

STEM = "F4UAV111"
ESP = STEM + ".esp"
PC = STEM + " - Main.ba2"
PS = STEM + " - Main_ps.ba2"
LOAD = b"interface/loadingmenu.swf"
HUD = phase542_subtitles.HUD
LEVEL = b"interface/levelupmenu.swf"
# Base records for which the Far Harbor chain changes. No DLC-local IDs are written.
CHAINS = {0x00065E65: "Scrapper01", 0x001D2483: "Scrapper02",
          0x0004D869: "ActionBoy01", 0x00065DF5: "ActionBoy02", 0x00065DF6: "ActionGirl02"}
START = ("P0", "P1", "K1", "K2", "K3")
CASES = {
    "P0": "Exact 0.6.6 bytes, private filenames",
    "P1": "Omit LoadingMenu only",
    "PK1": "K1 plugin and P1 archives: delegate five PERK overrides and omit LoadingMenu",
    "P2": "Omit HUDMenu only",
    "P3": "Only Strings in BA2, no Interface resources",
    "P4": "Only Interface in BA2, no Strings",
    "P5": "Original ESP only, no archives",
    "P6": "Single BobbyPin override as loader, original archives",
    "P7": "Undo just the two subtitle filters",
    "P8": "LoadingMenu without PS-specific font binding (conditional)",
    "K1": "Delegate five PERK overrides to official masters",
    "K2": "Omit LevelUpMenu only",
    "K3": "K1 and K2 together",
    "K4": "Delegate only Scrapper01 and Scrapper02",
}


def header(count):
    return pack_record(b"TES4", *plugin_header(count))


def variant_esp(blob, omit=None):
    """Keep complete raw records, changing only TES4 count and affected GRUP size."""
    _, meta, pos = poc.record(blob, 0, b"TES4")
    count = struct.unpack_from("<I", meta, 10)[0]
    require(blob[:pos] == header(count), "unexpected source plugin header")
    target = b"PERK" if omit else b"MISC"
    found, chunks, changed = set(), [], False
    while pos < len(blob):
        detail, body, end = poc.record(blob, pos, b"GRUP", group=True)
        if detail[:4] != target:
            if omit:
                chunks.append(blob[pos:end])
        else:
            require(not changed and detail[4:8] == bytes(4), "unexpected group")
            changed = True
            kept = []
            for path, sig, hdr, start, stop in base_records.records(body, 0, len(body)):
                require(not path and sig == target, "unexpected group member")
                form = phase42.form_id(hdr)
                wanted = omit if omit else {poc.TARGET: "BobbyPin"}
                if form in wanted:
                    raw = base_records.payload(body, hdr, start, stop)
                    names = [raw[i:j] for tag, _, i, j in base_records.fields(raw) if tag == b"EDID"]
                    require(names == [wanted[form].encode() + b"\0"] and form not in found,
                            f"wrong EDID or duplicate {form:08X}")
                    found.add(form)
                if (form in wanted) != bool(omit):
                    kept.append(body[start-poc.HEADER.size:stop])
            require(kept, "empty output group")
            data = b"".join(kept)
            chunks.append(poc.HEADER.pack(b"GRUP", len(data) + poc.HEADER.size, detail) + data)
        pos = end
    require(found == (set(omit) if omit else {poc.TARGET}), "missing requested records")
    result = header(count - len(found) if omit else 2) + b"".join(chunks)
    phase42.inline_dependencies(result)
    unified_archive.verify_base(result)
    def records(src, select):
        for path, _, detail, start, end in base_records.records(src, 0, len(src)):
            if not path:
                continue
            form = phase42.form_id(detail)
            if select and (form in omit if omit else form != poc.TARGET):
                continue
            yield path, src[start-poc.HEADER.size:end]

    require(all(a == b for a, b in zip_longest(records(blob, True), records(result, False))),
            "unexpected ESP delta")
    return result


def no_outline(movie):
    sub = phase542_subtitles
    seen = set()

    def undo(kind, body, parent):
        if parent != sub.SUBTITLES or kind not in (26, 70):
            return body
        require(kind == 70 and body.startswith(b"\x26\x01") and body.endswith(sub.OUTLINE),
                "unexpected HUD filter")
        depth, form = struct.unpack_from("<HH", body, 2)
        raw = body[:1] + body[2:-len(sub.OUTLINE)]
        require(form in sub.FIELDS and form not in seen and depth == sub.FIELDS[form][0]
                and raw.endswith(sub.FIELDS[form][1] + b"\0"), "unexpected subtitle placement")
        seen.add(form)
        return 26, raw

    result = ui_swf.transform(movie, undo)
    require(seen == set(sub.FIELDS) and ui_swf.movie_data(sub.outline(result)) == ui_swf.movie_data(movie),
            "subtitle control failed round trip")
    return result


def edit_archive(blob, case, *, unbound=None):
    rows, members = unified_archive.decode(blob)
    if case in ("P0", "P6", "K1", "K4"):
        return blob, []
    if case in ("P1", "P2", "K2", "K3"):
        name = {"P1": LOAD, "P2": HUD}.get(case, LEVEL)
        require(name in members, f"missing {name!r}")
        del members[name]
    elif case in ("P3", "P4"):
        prefix = b"strings/" if case == "P3" else b"interface/"
        require(all(n.startswith((b"strings/", b"interface/")) for n in members), "unexpected archive scope")
        members = {n: b for n, b in members.items() if n.startswith(prefix)}
    elif case == "P7":
        members[HUD] = no_outline(members[HUD])
    elif case == "P8":
        if unbound is None:
            return blob, []
        require(unbound != members[LOAD] and
                ui_swf.movie_data(phase542_fonts.bind_movie(LOAD, unbound)) == ui_swf.movie_data(members[LOAD]),
                "P8 unavailable: PS LoadingMenu differs by more than font binding or is identical")
        members[LOAD] = unbound
    else:
        raise ValueError("unknown archive variant")
    selected = [(i, r) for i, r in enumerate(rows) if r[0] in members]
    require(members and (len(selected) < len(rows) or case in ("P7", "P8")), "no archive change")
    result = base_assets.pack(io.BytesIO(blob), selected, members)
    check, decoded = unified_archive.decode(result)
    require(decoded == members and [r[0] for _, r in selected] == [r[0] for r in check],
            "archive readback mismatch")
    delta = [r[0].decode("ascii") for r in rows if r[0] not in members]
    if case in ("P7", "P8"):
        delta.append((HUD if case == "P7" else LOAD).decode("ascii"))
    return result, delta


def files_for(inputs, case):
    original, pc, ps = inputs
    plugin_case, archive_case = ("K1", "P1") if case == "PK1" else (case, case)
    plugin = original
    if plugin_case in ("K1", "K3", "K4"):
        omit = {k: v for k, v in CHAINS.items() if plugin_case != "K4" or v.startswith("Scrapper")}
        plugin = variant_esp(original, omit)
    elif plugin_case == "P6":
        plugin = variant_esp(original)
    files = {"Data/" + ESP: plugin}
    delta = {}
    if archive_case != "P5":
        unbound = unified_archive.decode(pc)[1][LOAD] if archive_case == "P8" else None
        for name, blob in ((PC, pc), (PS, ps)):
            files["Data/" + name], delta[name] = edit_archive(
                blob, archive_case, unbound=unbound if name == PS else None)
    report = {"case": case, "intent": CASES[case], "private": True, "source": "0.6.6",
              "runtime": "NOT VERIFIED", "archive_delta": delta,
              "sha256": {n: sha(b) for n, b in files.items()}}
    files["manifest.json"] = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    return files


def inputs(build, source, ps):
    if source is None:
        source = directory(directory(build, "artifacts"), "base-066")
    if ps is None:
        ps = directory(directory(directory(build, "phase54"), "ps5"), "Data") / phase54.PLAYSTATION_ARCHIVE
    esp = phase53.checked(source / phase54.PLUGIN, phase42.BASE_ESP_SHA)
    phase42.inline_dependencies(esp)
    unified_archive.verify_base(esp)
    return (esp, phase53.checked(source / phase54.ARCHIVE, phase54.GENERAL_SHA),
            phase53.checked(ps, phase54.PLAYSTATION_SHA))


def hud_control(parent):
    """H1 retains the rc3 plugin identity and drops only the custom HUD in CK and PS."""
    from tools import perks070
    root = directory(parent, "perks070-rc3")
    data = directory(directory(root, "ck"), "Data")
    raw = regular(root / "manifest.json").read_bytes()
    checks = regular(root / "SHA256SUMS").read_bytes().splitlines()
    require(f"{sha(raw)}  manifest.json".encode() in checks, "rc3 manifest checksum mismatch")
    manifest = json.loads(raw)
    require(manifest["candidate"] == "0.7.0-rc3" and manifest["private"] is True
            and manifest["rc2_ps_sha256"] == perks070.RC2_PS, "expected private rc3")
    files, inputs = {}, {}
    for name in (phase54.PLUGIN, phase54.ARCHIVE, phase54.PLAYSTATION_ARCHIVE):
        key = "ck/Data/" + name
        blob = regular(data / name).read_bytes()
        inputs[name] = sha(blob)
        require(inputs[name] == manifest["sha256"][key] and
                f"{inputs[name]}  {key}".encode() in checks, f"rc3 checksum mismatch: {name}")
        if name == phase54.PLUGIN:
            require(inputs[name] == perks070.RC1[name], "unexpected rc3 plugin")
        else:
            members = unified_archive.decode(blob)[1]
            require(LOAD not in members and HUD in members and LEVEL in members, "unexpected rc3 menus")
            blob, delta = edit_archive(blob, "P2")
            require(delta == [HUD.decode()], "unexpected H1 delta")
            perks070.verify_fields(blob, manifest["fields"])
        files[key] = blob
    report = {"case": "H1", "source": "0.7.0-rc3", "source_sha256": inputs,
              "removed": HUD.decode(), "private": True, "runtime": "NOT VERIFIED",
              "sha256": {key: sha(value) for key, value in files.items()}}
    files["manifest.json"] = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    return files


def run_hud(parent, args):
    require(not (args.cases or args.source or args.ps), "rc3 HUD cannot mix with 0.6.6 inputs")
    dest = child(parent, "ps4-rc3-hud-" + args.run)
    finish_control(parent, dest, hud_control(parent), args.action)


def minimal_control(parent):
    """H2 replaces only H1's ESP. Authenticate H1 against the pinned rc3 inputs."""
    src = directory(parent, "ps4-rc3-hud-h1")
    files = hud_control(parent)
    phase4326.verify(src, files)
    pins = json.loads(files["manifest.json"])["sha256"]
    key = "ck/Data/" + phase54.PLUGIN
    files[key] = variant_esp(files[key])
    require(sha(files[key]) != pins[key], "H2 plugin must differ from H1")
    payload = {name: blob for name, blob in files.items() if name.startswith("ck/Data/")}
    hashes = {name: sha(blob) for name, blob in payload.items()}
    require({name for name in hashes if hashes[name] != pins[name]} == {key},
            "only the H1 plugin may change")
    report = {"case": "H2", "source": src.name, "private": True, "runtime": "NOT VERIFIED",
              "source_sha256": {Path(name).name: digest for name, digest in pins.items()},
              "retained": ["MISC:0000000A"], "sha256": hashes}
    payload["manifest.json"] = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    payload["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(payload.items())).encode()
    return payload


def finish_control(parent, dest, files, action):
    case = json.loads(files["manifest.json"])["case"]
    if action == "verify":
        require(dest.is_dir(), f"missing {case} package")
    if action == "build" and not dest.exists():
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            stage = Path(temp) / "candidate"
            for name, blob in files.items():
                path = stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(blob)
            phase4326.verify(stage, files)
            stage.rename(dest)
    phase4326.verify(dest, files)
    print(f"Private {case}. Console NOT VERIFIED.", dest / "ck/Data")
    print(files["SHA256SUMS"].decode(), end="")
    if action == "build":
        from tools.current_package import publish
        payload = {Path(k).name: v for k, v in files.items() if k.startswith("ck/Data/")}
        print("ESP + PS BA2 bytes:", len(payload[phase54.PLUGIN]) + len(payload[phase54.PLAYSTATION_ARCHIVE]))
        publish(parent.parent, dest.name, payload, json.loads(files["manifest.json"])["source_sha256"])


def run(args):
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,36}", args.run), "invalid run name")
    cases = args.cases or START
    require(len(set(cases)) == len(cases), "duplicate case")
    build = directory(phase54.ROOT, "build")
    parent = directory(build, "phase4", create=args.action == "build")
    if getattr(args, "minimal_h1", False):
        require(not (args.rc3_hud or args.cases or args.source or args.ps), "H2 requires H1 only")
        dest = child(parent, "ps4-minimal-" + args.run)
        return finish_control(parent, dest, minimal_control(parent), args.action)
    if getattr(args, "rc3_hud", False):
        return run_hud(parent, args)
    dest = child(parent, "ps4-066-" + args.run)
    src = inputs(build, args.source, args.ps)
    if args.action == "build":
        require(not dest.exists(), "run exists, choose a new --run")
        size = sum(map(len, src)) * len(cases) + 16 * 1024 * 1024
        require(shutil.disk_usage(parent).free >= size, f"need up to {size} bytes, select fewer cases")
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            stage = Path(temp) / "controls"
            for case in cases:
                files = files_for(src, case)
                for name, blob in files.items():
                    target = stage / case / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(blob)
                phase4326.verify(stage / case, files)
                del files
            stage.rename(dest)
    require(dest.is_dir() and {p.name for p in dest.iterdir()} == set(cases), "case set mismatch")
    for case in cases:
        folder = directory(dest, case)
        expected = files_for(src, case)
        phase4326.verify(folder, expected)
        print(case, sha(regular(folder / "SHA256SUMS").read_bytes()), folder / "Data")
    print("Private CK inputs only. Console delivery and runtime NOT VERIFIED.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("build", "verify"))
    parser.add_argument("--run", required=True)
    parser.add_argument("--minimal-h1", action="store_true", help="H2: keep H1 archives and only BobbyPin")
    parser.add_argument("--rc3-hud", action="store_true", help="H1 from perks070-rc3 without HUDMenu")
    parser.add_argument("--source", type=Path, help="0.6.6 directory with ESP and PC BA2")
    parser.add_argument("--ps", type=Path, help="original 0.6.6 Main_ps.ba2")
    parser.add_argument("--cases", nargs="+", choices=tuple(CASES))
    try:
        run(parser.parse_args())
    except (OSError, ValueError, KeyError, TypeError, struct.error) as exc:
        parser.exit(1, f"PS4 diagnostics stopped: {exc}\n")


if __name__ == "__main__":
    main()
