"""Prepare private 0.7.0 PC ZIPs and separate CK inputs. Never stage or publish."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from tools import phase4321, phase52, phase53, phase54, run_profile, unified_archive
from tools.phase12_inputs import sha
from tools.run_profile import child, directory, regular, require

ESP = "F4UAWasteland.esp"
GENERAL = "F4UAWasteland - Main.ba2"
XBOX = "F4UAWasteland - Main_xbox.ba2"
PS = "F4UAWasteland - Main_ps.ba2"
OWNER = "DLCworkshop01.esm"
BASE = {phase54.PLUGIN: phase54.SAFE_ESP_SHA, phase54.ARCHIVE: phase54.GENERAL_SHA,
        phase54.XBOX_ARCHIVE: phase54.XBOX_SHA, phase54.PLAYSTATION_ARCHIVE: phase54.PLAYSTATION_SHA}


def workshop_zip(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as package:
        for name in (ESP, GENERAL):
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            package.writestr(entry, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def decoded(blob):
    stream = io.BytesIO(blob)
    rows = list(phase52.ba2_directory(stream))
    require(len(rows) == len({row[0] for row in rows}), "duplicate BA2 member")
    return phase52.members(io.BytesIO(blob))


def products(base, dlc, platform, archive2):
    sources = {}
    targets = ("pc", "xbox", "ps5") if platform == "all" else ("pc",)
    for target in targets:
        for name in phase54.NAMES[target]:
            sources[name] = phase53.checked(base / target / "Data" / name, BASE[name])
    module = {name: phase53.checked(dlc / name, run_profile.WW[name]) for name in (ESP, GENERAL)}
    general = module[GENERAL]
    require(set(decoded(general)) == set(phase4321.audit.table_names(OWNER)), "unexpected DLC members")
    tables = phase4321.tables(general, OWNER)
    require(len(tables) == 3 and sum(map(len, tables.values())) == 619, "expected 619 Wasteland IDs")
    if platform == "all":
        require(decoded(sources[phase54.ARCHIVE]) == decoded(sources[phase54.XBOX_ARCHIVE]),
                "Base PC/Xbox mismatch")
        require(archive2 and archive2.is_absolute(), "all requires an absolute --archive2 path")
        module[XBOX] = phase54.build_xbox_archive(general, archive2)
        require(decoded(module[XBOX]) == decoded(general), "Wasteland PC/Xbox mismatch")
        # Text tables only. Private PS naming trial, no Base font conversion.
        module[PS] = general

    files = {"pc/F4UABase-0.7.0.zip": phase54.mod_manager_zip(sources),
             "pc/F4UAWasteland-0.7.0.zip": workshop_zip(module)}
    for key, group in (("base", sources), ("wasteland", module)):
        for name, data in group.items():
            files[f"ck/{key}/Data/{name}"] = data
    suffix = {"pc": GENERAL, "xbox": XBOX, "ps5": PS}
    manifest = {"candidate": "0.7.0", "private": True, "console_runtime": "unverified",
                "wasteland_requires": [OWNER, phase54.PLUGIN],
                "ck_selection": {t: {"base": [phase54.PLUGIN, phase54.NAMES[t][-1]],
                                     "wasteland": [ESP, suffix[t]]} for t in targets},
                "sha256": {name: sha(data) for name, data in files.items()}}
    files["manifest.json"] = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    return files


def verify(root, expected):
    seen = set()

    def visit(folder):
        for path in folder.iterdir():
            key = path.relative_to(root).as_posix()
            child(folder, path.name)
            if path.is_dir():
                require(any(n.startswith(key + "/") for n in expected), f"unexpected directory {key}")
                visit(path)
            else:
                require(key in expected and regular(path).read_bytes() == expected[key], f"unexpected data {key}")
                seen.add(key)
    visit(root)
    require(seen == expected.keys(), f"missing files: {sorted(expected.keys() - seen)}")


def run(args):
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,48}", args.run), "invalid run name")
    build = directory(phase54.ROOT, "build")
    parent = directory(build, "phase4", create=args.action == "build")
    unified = getattr(args, "unified", False)
    integrated = getattr(args, "integrated", False)
    perks = getattr(args, "perks", False)
    prefix = "candidate070-" if integrated else "unified070-" if unified else "release070-"
    if perks:
        prefix = "perks070-"
    pin = getattr(args, "pin", False)
    require(not pin or (perks and args.action == "verify"), "--pin requires perks070 verify")
    rc3 = getattr(args, "rc3", False)
    require(not rc3 or (perks and args.platform == "all" and not pin and args.run != "rc2"),
            "--rc3 requires perks070, all platforms, a fresh run name and no --pin")
    require(not (perks and args.run == "rc3" and not rc3), "use --rc3 for run rc3")
    dest = child(parent, prefix + args.run)
    if args.action == "build":
        require(not dest.exists(), f"already exists: {dest}")
    else:
        require(dest.is_dir(), f"missing candidate: {dest}")
    builder = unified_archive.products if unified else products
    if integrated:
        from tools import integrated070
        builder = integrated070.products
    if perks:
        from tools import perks070
        builder = perks070.products
    files = builder(args.base, build if perks else args.dlc, args.platform, args.archive2,
                    **({"rc3": True} if rc3 else {}))
    if args.action == "build":
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            stage = Path(temp) / "candidate"
            for name, blob in files.items():
                path = stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(blob)
            verify(stage, files)
            stage.rename(dest)
    verify(dest, files)
    if pin:
        folder = directory(directory(build, "profiles"), run_profile.PERKS, create=True)
        config = child(folder, "package.json")
        value = {"run": args.run, "pc_sha256": sha(files["ck/Data/" + phase54.ARCHIVE]),
                 "manifest_sha256": sha(files["manifest.json"])}
        if config.exists():
            require(json.loads(regular(config).read_bytes()) == value, "different profile pin, preserve for recovery")
        else:
            with config.open("x", encoding="utf-8") as stream:
                json.dump(value, stream, sort_keys=True)
    if args.action == "build" and args.platform == "all" and (unified or integrated or perks):
        from tools.current_package import publish
        payload = {Path(k).name: v for k, v in files.items() if k.startswith("ck/Data/")}
        publish(build, dest.name, payload)
    print(dest, sha(files["SHA256SUMS"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--perks", action="store_true", help="RC2 from pinned Integrated rc1 ck/Data")
    mode.add_argument("--integrated", action="store_true", help="private integrated trial from Unified ck/Data")
    mode.add_argument("--unified", action="store_true", help="experimental single-ESP package")
    parser.add_argument("action", choices=("build", "verify"))
    parser.add_argument("--rc3", action="store_true", help="apply the reviewed rc3 perk text corrections")
    parser.add_argument("--pin", action="store_true", help="save verified rc2 profile hashes without staging")
    parser.add_argument("--platform", required=True, choices=("pc", "all"))
    parser.add_argument("--run", required=True)
    parser.add_argument("--base", type=Path)
    parser.add_argument("--dlc", type=Path, default=phase54.BUILD / "artifacts/dlc")
    parser.add_argument("--archive2", type=Path, default=os.getenv("F4UA_ARCHIVE2"))
    try:
        args = parser.parse_args()
        if args.base is None:
            args.base = phase54.OUT
            if args.integrated:
                args.base = phase54.BUILD / "phase4/unified070-u27a-all1/ck/Data"
            if args.perks:
                args.base = phase54.BUILD / "phase4/candidate070-rc1/ck/Data"
        run(args)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Package 0.7.0 stopped: {exc}\n")


if __name__ == "__main__":
    main()
