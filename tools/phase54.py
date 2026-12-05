"""Package the reviewed unified localization for Steam and console CK staging."""
import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from tools import pc_profile, phase52, phase53, phase53_readback
from tools.base_port import ARCHIVE, BUILD, PLAYSTATION_ARCHIVE, PLUGIN, install_payload
from tools.install_phase12 import DEFAULT_DATA
from tools.phase12 import ROOT, write_atomic
from tools.phase12_inputs import file_sha, sha


XBOX_ARCHIVE = "F4UABase - Main_xbox.ba2"
XBOX_SHA = "6d05390d22c5548718791726d2b55293d29c3e9c69bf785e5ebf4d273a7c55b0"
NAMES = {"pc": (PLUGIN, ARCHIVE), "ps5": (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE),
         "xbox": (PLUGIN, XBOX_ARCHIVE)}
ZIP = "F4UA-PC.zip"
OUT = BUILD / "phase54"


def build_xbox_archive(general, archive2):
    members = phase52.members(io.BytesIO(general))
    archive2 = archive2.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="f4ua-xbox-") as temporary:
        root = Path(temporary)
        data = root / "Data"
        paths = []
        for name, blob in members.items():
            path = data / name.decode("ascii")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(blob)
            paths.append(str(path.relative_to(root)))
        listing = root / "members.txt"
        listing.write_text("\n".join(paths) + "\n", encoding="ascii")
        result = root / XBOX_ARCHIVE
        subprocess.run([str(archive2), "-create=" + str(result), "-sourceFile=" + str(listing),
                        "-root=" + str(data), "-format=General", "-compression=None", "-quiet"],
                       cwd=root, check=True)
        archive = phase53.checked(result, XBOX_SHA)
        if phase52.members(io.BytesIO(archive)) != members:
            raise ValueError("Xbox Archive2 output changed the contents of the localization")
        return archive


def mod_manager_zip(payload):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as package:
        for name in NAMES["pc"]:
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            package.writestr(entry, payload[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()


def products(target, esp, archive):
    payload = {name: esp if name == PLUGIN else archive for name in NAMES[target]}
    files = {"Data/" + name: blob for name, blob in payload.items()}
    if target == "pc":
        files[ZIP] = mod_manager_zip(payload)
    manifest = {n: {"sha256": sha(b), "bytes": len(b)} for n, b in files.items()}
    files["manifest.json"] = phase53.json_bytes({"platform": target, "files": manifest})
    files["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    return files


def write_products(directory, files, shared):
    for name, blob in files.items():
        path = directory / name
        if name.startswith("Data/"):
            digest = sha(blob)
            source = shared.get(digest)
            if source is None and path.is_file() and file_sha(path) == digest:
                shared[digest] = path
                continue
            if source is not None:
                path.parent.mkdir(parents=True, exist_ok=True)
                # Link only private build outputs. Installation always copies bytes.
                with tempfile.TemporaryDirectory(dir=path.parent) as temporary:
                    link = Path(temporary) / "payload"
                    try:
                        os.link(source, link)
                    except OSError:
                        pass  # Filesystems without hard links receive ordinary copies.
                    else:
                        link.replace(path)
                        continue
            shared[digest] = path
        elif path.is_file() and file_sha(path) == sha(blob):
            continue
        write_atomic(path, blob)


def verify_products(directory, files):
    actual = {p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()}
    if actual != files.keys():
        raise ValueError(f"Unexpected or missing files in {directory}: {sorted(actual ^ files.keys())}")
    for name, blob in files.items():
        if file_sha(directory / name) != sha(blob):
            raise ValueError(f"Package readback failed: {directory / name}")
    if ZIP in files:
        with zipfile.ZipFile(directory / ZIP) as package:
            if package.namelist() != list(NAMES["pc"]):
                raise ValueError("Unexpected mod-manager ZIP layout")
            for name in NAMES["pc"]:
                if package.read(name) != files["Data/" + name]:
                    raise ValueError(f"ZIP differs from verified Data/{name}")


def import_phase53(directory):
    esp = phase53.checked(directory / PLUGIN, phase53.ESP_B)
    archive = phase53.checked(directory / ARCHIVE, phase53.PRODUCTION_BA2)
    expected = phase52.package(esp, archive)
    expected_hashes = {name: sha(expected[name]) for name in NAMES["ps5"]}
    if (file_sha(directory / PLAYSTATION_ARCHIVE) != phase53.PRODUCTION_BA2
            or (directory / "SHA256SUMS").read_bytes() != expected["SHA256SUMS"]
            or json.loads((directory / "artifact-manifest.json").read_bytes()) != {phase53.MODE_B: expected_hashes}):
        raise ValueError(f"Unrecognized Phase 5.3 production manifest or PlayStation archive: {directory}")
    return esp, archive


def run(args, out):
    targets = tuple(NAMES) if args.platform == "all" else (args.platform,)
    first = targets[0]
    source = out / first / "Data"
    archive_name = NAMES[first][1]
    if args.action == "build":
        if args.from_phase53:
            esp, archive = import_phase53(args.from_phase53)
        else:
            rendered = phase53.generate(args.data, args.baseline, args.font_dir, args.java)
            esp, archive = rendered[PLUGIN], rendered[ARCHIVE]
    else:
        esp = phase53.checked(source / PLUGIN, phase53.ESP_B)

    shared = {}
    for target in targets:
        directory = out / target
        if args.action == "build":
            target_archive = (build_xbox_archive(archive, args.archive2 or args.data.parent / "Tools/Archive2/Archive2.exe")
                              if target == "xbox" else archive)
        else:
            target_archive = phase53.checked(directory / "Data" / NAMES[target][1],
                                             XBOX_SHA if target == "xbox" else phase53.PRODUCTION_BA2)
        files = products(target, esp, target_archive)
        if args.action == "build":
            write_products(directory, files, shared)
        verify_products(directory, files)
        print(f"{target}  {directory / 'SHA256SUMS'}  {file_sha(directory / 'SHA256SUMS')}", flush=True)

    # All selected packages just matched the same pinned payload, including each ZIP member.
    report = phase53_readback.audit(source, args.data, args.baseline, archive_name=archive_name)
    print(f"Verified {report['overrides_verified']} overrides, {report['approved_game_field_edits']} repairs, "
          f"{sum(report['table_entries'].values())} strings and {len(report['gallery']['typefaces'])} faces.")
    if args.action == "install":
        destination = (args.install_to or args.data).resolve()
        payload = {n: esp if n == PLUGIN else target_archive for n in NAMES[first]}
        install_payload(payload, destination, backup_root=BUILD / "phase54-backups")
        for name, blob in payload.items():
            print(f"{destination / name}  {sha(blob)}")
        if first == "pc" and (args.profile or args.install_to is None):
            pc_profile.configure(args.profile or pc_profile.documents_profile())


def main():
    baseline, font = phase53.defaults()
    linked = ROOT / "local/phase511-worktree/build/phase511"
    if not (baseline / phase53.MODE_A / PLUGIN).is_file() and linked.is_dir():
        baseline = linked
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify", "install"))
    parser.add_argument("--platform", required=True, choices=(*NAMES, "all"))
    parser.add_argument("--from-phase53", type=Path, help="reuse an authenticated Phase 5.3 production build")
    parser.add_argument("--data", type=Path, default=Path(os.getenv("F4UA_DATA", DEFAULT_DATA)))
    parser.add_argument("--baseline", type=Path, default=Path(os.getenv("F4UA_PHASE511", baseline)))
    parser.add_argument("--font-dir", type=Path, default=Path(os.getenv("F4UA_FONT_DIR", font)))
    parser.add_argument("--java", default=os.getenv("F4UA_JAVA", "java"))
    parser.add_argument("--archive2", type=Path, help="installed Creation Kit Archive2.exe (Xbox build)")
    parser.add_argument("--install-to", type=Path)
    parser.add_argument("--profile", type=Path, help="PC player's Settings/INI directory (supports mod-manager profiles)")
    args = parser.parse_args()
    if args.from_phase53 and args.action != "build":
        parser.error("--from-phase53 applies to build")
    if args.install_to and args.action != "install":
        parser.error("--install-to applies to install")
    if args.profile and (args.action != "install" or args.platform != "pc"):
        parser.error("--profile applies only to PC installation")
    if args.action == "install" and (args.platform == "all" or not (args.install_to or args.data).is_dir()):
        parser.error("select one platform and an existing installation Data directory")
    if args.action == "build":
        OUT.mkdir(parents=True, exist_ok=True)
    try:
        # An install/verify must observe one complete build even during a rebuild.
        lock = OUT / ".package.lock"
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_TEMPORARY", 0)
        descriptor = os.open(lock, flags)
        try:
            run(args, OUT)
        finally:
            os.close(descriptor)
            if os.name != "nt":
                lock.unlink()
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
