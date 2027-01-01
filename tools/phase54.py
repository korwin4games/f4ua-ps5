"""Package the reviewed unified localization for Steam and console CK staging."""
import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from tools import pc_profile, phase52, phase53, phase53_fonts, phase53_readback, phase542_fonts, phase542_subtitles
from tools import enclave_weapon_paint, workshop_ui
from tools.base_assets import UI, pack, ui_lines
from tools.base_menus import MAIN
from tools.base_port import ARCHIVE, BUILD, PLAYSTATION_ARCHIVE, PLUGIN, SAFE_ESP_SHA, install_payload
from tools.install_phase12 import DEFAULT_DATA
from tools.phase12 import ROOT, write_atomic
from tools.phase12_inputs import file_sha, sha
from tools.ui_swf import transform


XBOX_ARCHIVE = "F4UABase - Main_xbox.ba2"
GENERAL_SHA = "5c3a071104ebc0e136fe974c1d02d678f2e6bd3e53365d2db06156278dc8ad12"
PLAYSTATION_SHA = "514d6ccf8a553b4f9828fc1ac726d1c14e4e1929aab77e5cabe2b0db17f72739"
XBOX_SHA = "0bc000b68b9db979240f587b2680f39d2842e2d70bca6400d6fa10783bdf2e40"
NAMES = {"pc": (PLUGIN, ARCHIVE), "ps5": (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE),
         "xbox": (PLUGIN, XBOX_ARCHIVE)}
ZIP = "F4UA-PC.zip"
OUT = BUILD / "phase54"
NEWS_HEADING = "Оновлення Fallout 4"


def shared_interface(general, data):
    stream = io.BytesIO(general)
    rows = list(phase52.ba2_directory(stream))
    stream.seek(0)
    members = phase52.members(stream)
    key = "$CREATION CLUB NEWS"
    before = ui_lines(members[UI])[1][key]
    original = (key + "\t" + before).encode("utf-16le")
    if members[UI].count(original) != 1:
        raise ValueError("ambiguous news dictionary entry")
    members[UI] = members[UI].replace(original, (key + "\t" + NEWS_HEADING).encode("utf-16le"))
    changed = []

    def title(kind, body, parent):
        if kind == 37 and parent is None and int.from_bytes(body[:2], "little") == 141:
            if body.count(before.encode()) != 1:
                raise ValueError("unexpected text in main-menu news heading")
            changed.append(141)
            return body.replace(before.encode(), NEWS_HEADING.encode())
        return body

    members[MAIN] = transform(members[MAIN], title)
    if changed != [141]:
        raise ValueError("missing or duplicate main-menu news heading")
    hud = phase542_subtitles.HUD
    members[hud] = phase542_subtitles.outline(members[hud])
    with (data / "Fallout4 - Interface.ba2").open("rb") as stock:
        rows_by_name = {r[0]: r for r in phase52.ba2_directory(stock)}
        english = ui_lines(phase52.extract(stock, rows_by_name[UI]))[1]
        location = phase52.commonwealth_label(phase52.extract(stock, rows_by_name[phase52.EN_STRINGS]),
                                              members[phase52.EN_STRINGS])
    ukrainian = ui_lines(members[UI])[1]
    for stem in (*workshop_ui.ITEM_CARDS, "hudmenu"):
        path = f"interface/{stem}.swf".encode()
        members[path] = workshop_ui.localize(stem, members[path], english, ukrainian, location)
    pipboy = phase542_fonts.PIPBOY
    members[pipboy] = phase542_fonts.uniform_pipboy_tabs(members[pipboy])
    library = phase53_fonts.LIB
    members[library] = phase542_fonts.include_roboto_license(members[library])
    paint, headers = enclave_weapon_paint.localized_tables(data)
    members.update(paint)
    return pack(stream, list(enumerate(rows)), members, extra_headers=headers)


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
        archive = result.read_bytes()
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


def products(target, esp, archive, *, playstation=None):
    payload = {name: esp if name == PLUGIN else archive for name in NAMES[target]}
    if target == "ps5":
        if playstation is None:
            raise ValueError("Missing PlayStation font archive")
        payload[PLAYSTATION_ARCHIVE] = playstation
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
    if args.action == "build":
        if args.from_phase53:
            esp, archive = import_phase53(args.from_phase53)
        else:
            print(f"Phase 5.1.1 inputs: {args.baseline}", flush=True)
            print(f"Phase 5.2 font directory: {args.font_dir}", flush=True)
            rendered = phase53.generate(args.data, args.baseline, args.font_dir, args.java)
            esp, archive = rendered[PLUGIN], rendered[ARCHIVE]
        from tools.phase4321 import strip
        if sha(esp) != phase53.ESP_B:
            raise ValueError("Unexpected pre-0.7 Base")
        esp = strip(esp)
        if sha(esp) != SAFE_ESP_SHA:
            raise ValueError("Unexpected universal Base")
        shared_movies = shared_interface(archive, args.data)
        archive = phase542_fonts.pc_documents_and_perks(shared_movies)
        if sha(archive) != GENERAL_SHA:
            raise ValueError("Shared interface differs from the reviewed general archive")
    else:
        esp = phase53.checked(out / targets[0] / "Data" / PLUGIN, SAFE_ESP_SHA)

    shared = {}
    payload = {}
    for target in targets:
        directory = out / target
        if args.action == "build":
            target_archive = (build_xbox_archive(archive, args.archive2 or args.data.parent / "Tools/Archive2/Archive2.exe")
                              if target == "xbox" else archive)
            if target == "xbox" and sha(target_archive) != XBOX_SHA:
                raise ValueError("Xbox interface differs from the reviewed Xbox archive")
        else:
            target_archive = phase53.checked(directory / "Data" / NAMES[target][1],
                                             XBOX_SHA if target == "xbox" else GENERAL_SHA)
        playstation = None
        if target == "ps5":
            if args.action == "build":
                playstation = phase542_fonts.playstation(shared_movies, args.data / "Fallout4 - Interface.ba2")
                if sha(playstation) != PLAYSTATION_SHA:
                    raise ValueError("PlayStation font archive differs from the reviewed render")
            else:
                playstation = phase53.checked(directory / "Data" / PLAYSTATION_ARCHIVE, PLAYSTATION_SHA)
        files = products(target, esp, target_archive, playstation=playstation)
        if args.action == "build":
            write_products(directory, files, shared)
        verify_products(directory, files)
        print(f"{target}  {directory / 'SHA256SUMS'}  {file_sha(directory / 'SHA256SUMS')}", flush=True)
        archive_name = PLAYSTATION_ARCHIVE if target == "ps5" else NAMES[target][1]
        report = phase53_readback.audit(directory / "Data", args.data, args.baseline, archive_name=archive_name, universal=True)
        print(f"{target}: verified {report['overrides_verified']} overrides, {report['approved_game_field_edits']} repairs, "
              f"{sum(report['table_entries'].values())} strings and {len(report['gallery']['typefaces'])} faces.", flush=True)
        if args.action in ("build", "install"):
            for name in NAMES[target]:
                payload[name] = files["Data/" + name]

    if args.action == "build" and args.platform == "all":
        from tools.current_package import publish
        publish(BUILD, out.name, payload)
    if args.action == "install":
        destination = (args.install_to or args.data).resolve()
        profile_step = None
        if args.platform == "pc" and (args.profile or args.install_to is None):
            profile = args.profile or pc_profile.documents_profile()
            profile_step = lambda: pc_profile.configure(profile)
        install_payload(payload, destination, backup_root=BUILD / "phase54-backups",
                        after_install=profile_step)
        for name, blob in payload.items():
            print(f"{destination / name}  {sha(blob)}")


def main():
    baseline, font = phase53.defaults()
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
    if args.action == "install" and not (args.install_to or args.data).is_dir():
        parser.error("select an existing installation Data directory")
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
