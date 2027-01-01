"""Build, verify or stage the separate base-game candidate for an unpublished PS5 test."""
import argparse
from collections import Counter
import json
import mmap
import os
from pathlib import Path
import subprocess
import tempfile

from tools.base_assets import archive_resources, extract, merge_tables
from tools import phase51_ui, phase511, ui_font_audit
from tools.phase511_ui import captions_for
from tools.tables import compare
from tools.game_warning_repairs import APPROVED, UnusedObjectBinding, repair_game_fields, validate_missing_targets
from tools.base_plugin import build_plugin
from tools.base_records import editor_texts
from tools.install_phase12 import DEFAULT_DATA
from tools.phase12 import ARCHIVE_SHA, ENGLISH_SHA, MASTER_SHA, ROOT, check_voice_assets, write_atomic
from tools.phase12_inputs import ba2_directory, base_tables, file_sha, parse_tables, sha

PLUGIN = "F4UABase.esp"
ARCHIVE = "F4UABase - Main.ba2"
PLAYSTATION_ARCHIVE = "F4UABase - Main_ps.ba2"
BUILD = ROOT / "build"
PREVIOUS_ARCHIVE_SHA = "53036c77af0239cb5c484581a59c51fc26d9891339750c7508246b38b9e3aec6"
DICTIONARY_ARCHIVE_SHA = "6f3b3b28058181b73e95d5f6e6fe046ada7101a77af25aa0709c97c05d0ed1d8"
MENU_ARCHIVE_SHA = "1dc619157d8f33b37592de8e5e928cf7d4b1ec2a2a06ad239da359c7ca269292"
PHASE51_ARCHIVE_SHA = "9ec2d45a6761be4abbfa70a6604af856b4e99f42dbb7f95a666fd7b1d992e0e5"
PHASE511_ARCHIVE_SHA = "df8fba2ca9c2f2cc037c8817b68a2240a9baffbc98cd00b9c2f907809635fda4"
UI_ARCHIVE_HASHES = frozenset((
    # Release manifests for the normal, delivery and glyph packages.
    "21b806bab8e2e56f6805584af8db7a80503e476cfa687ec36f611d2ed7415f23",
    "9fad8f74afabc71556f26cf11264c9d7374a95af1bf6967eb3310d49e9a4573c",
    "315961e41795176c34afe6cf2620f9c140206bda045c2549c200957fb61c3c49",
    "031f2033161e22e1cb0b27d1c4855d1b59efa17da9a477c2f8f0f5f743b196b5",
    "cb8c81d1d757cb5c97b965decb2da3986d243935c57bbd86090936ab332dc877",
    "a20078c9b1e80d808361945bb45992848d3fe4af1d3d94248d7661499aad593b",
    "5ea0407869ee4fa1e46489cc07493b44c07d853cd0fdceaf8d11b3d6d6a7d3bc",
    "386e4e56463feac0850939dabf2c141066003da0ba8042563cd1aca605856c5f",
    "32b1bf36fe2684333bc59e03b04ec24c994f2c3b3666abf6e7f507bb33450e2f",
    "3ae16c6dbb368067d7332253ff62c0701d8faf8f86f0a84be7d9c5df43d118f2",
    "fe06cfdcefcdd0c9530337d576fafaca6a536364f438ed6030b608f6fa270ed1",
    "4d3ebc0b7694962ddc0bbba6a70c6e3b32f3ab5edbb418bb9f6c6a7957d90259",
))
KNOWN_ARCHIVE_HASHES = UI_ARCHIVE_HASHES | frozenset((PREVIOUS_ARCHIVE_SHA, DICTIONARY_ARCHIVE_SHA, MENU_ARCHIVE_SHA,
                                 PHASE51_ARCHIVE_SHA, PHASE511_ARCHIVE_SHA,
                                 "6f10964c605601fe7f9e4798dc9209867f1ea878a8fbbcca2b89afd004a0efdf",
                                 "631a3ebd2fcae32ad282baaafa40f21e478e4b521af521cf6a8c15b77a590f42",
                                 "1c22aaef784b6e65ac2bbcd636752030304dde4e3e256a6431ea2187eab73900",
                                 "a78d8a04c8e554dabee7298ee83f957c4bc2b3b6c50bbeb0784909951fec90aa",
                                 "13b1d0426ea9a16072c72aaaff0a3240f38608b4de132a1cfee7cd46b584e4d7"))
SAFE_ESP_SHA = "3160a0cbd46d1fc293f5711a4617ccc1364b9d388f236b856f7a77d596c0203f"
KNOWN_INSTALLS = {
    PLUGIN: {SAFE_ESP_SHA, "86b9ffe040e8ef90f40f35ba22f24c1a177ddf7e19b6de5ef38c4dacad2827e9",
             "120a285ef986dc290269a26880fdd121f31605c8e78ccac5a4fd0df980b84612",
             "b0519160522c69cc55d783ee009b281324c763a02056bb753689e9f6b0cfac79",
             "d41efa1c6d8acc7f4375f3c627f78539644b64a1ea379ca58afc7246827ff239",
             "59122d8fad0a401e5e68091fcced958af3bec07895666c0c05e4342d9ba3bf7a",
             "e4dcec4b67e8b3aacc24f310e142027923878a31028dac2db0c3b4b7a797bd0e",
             "8999954d919af3f542fa29dd308f13cb445b78d62aecd420247880847d43c876",
             "00284e2a001e819a2b7257c52ef0fecb792626723b956c8f48ac171329c079f5",
             "5708d73877645ad9f592aafd9f1805a215600e9504896585ef46d18d2e6fdb28",
             "22ebae17d6b707000ff06015475cb7c22f3e86adfc82d07ede7c80fa6ef92e81",
             "bed498028ef9162170b517cafa31bf30420c6d36fdae3472398de6e993cc124a"},
    ARCHIVE: KNOWN_ARCHIVE_HASHES | {"e1e4e8abd36d1a584337de4dbe65a24756e2532f584fcee677d455b1e34705fa",
                                     "bf7c09f6b4ec5fb08ed85e9b68d36650e1980f6615ebc508abe99995c395a967",
                                     "4dd29160ee45890514538995fa8878b2aa89a5b8377ad8e9e4b5d131b5a73226",
                                     "70856527334cd06ab9f701611156b63c20c603bf0e526060aa185602e844b73a",
                                     "b79a7e6d5570798167a80c267b6f9f13838218605fac9450299b63a9600a6658",
                                     "5c3a071104ebc0e136fe974c1d02d678f2e6bd3e53365d2db06156278dc8ad12",
                                     "390dd0cd42407d2163342fb494e6e44598bbbbf35c117f18ac3bb8ac53bb5c14"},
    PLAYSTATION_ARCHIVE: KNOWN_ARCHIVE_HASHES | {"53bb21117fe66898ee4e829f9334c70feb998a97faf544ed9698ff5203a8afb0",
                                                 "2eac5dadcb4dd49abe8bf33a1f1e346969d5f2a87f6459e5d7021bbc2cb0e397",
                                                 "94f0277796edbec00769d5f49f95e91edf56465d49cf8972a3ce804f507b2cee",
                                                 "89e0ac214493aa910aa5368c47acd981f76baa8fb1317f60ebfde40ed0524bce",
                                                 "514d6ccf8a553b4f9828fc1ac726d1c14e4e1929aab77e5cabe2b0db17f72739",
                                                 "5dc4ffb589c7a4298715ca6bdf920278926228862492afa232fded444bba7f0c"},
    "F4UABase - Main_xbox.ba2": {"6d05390d22c5548718791726d2b55293d29c3e9c69bf785e5ebf4d273a7c55b0",
                                 "07fa5106cde9070f302faa9a26ebf0162a571354ed248bae7bdb49c095ea01d9",
                                 "4b6336928d60a947ab580062710931d4c8ab64b884fddafd536606bef4640e99",
                                 "cec67dbe9ef2f7802ade454faece0de13997a83863c46ff6f039df9bc2171ee6",
                                 "e254534c99f72fd1140c330255b4e1f6be8024b6175659815be82f0d76fea738",
                                 "d7fe78ee34d5af8f83e340543a65f55e59e42707c1c888eff03d3aa7e77dceea",
                                 "186252fc2e5af7d2e566e00a16bdbb57b76cf8a5ce5cba7e5494e1104d32a894",
                                 "0a5b02057f6f02814979799faf7f5e9e54f218bc53a337539630ea361e89acb2",
                                 "0bc000b68b9db979240f587b2680f39d2842e2d70bca6400d6fa10783bdf2e40",
                                 "269167af0ee64cb8c43bef7e51750aecb7a610c41115b87b1f09e3ac76aaa3c7"},
}


def generate(data, f4ua, tar, *, stock_mq101=False, menu_text=False, phase51=False, fix_game_warnings=False,
             game_repairs=APPROVED):
    phase51 = phase51 or fix_game_warnings
    stock = data / "Fallout4 - Interface.ba2"
    if file_sha(f4ua) != ARCHIVE_SHA:
        raise ValueError("F4UA archive SHA-256 differs from reviewed input")
    raw_en, raw_ua = base_tables(stock, f4ua, tar)
    if {kind: sha(blob) for kind, blob in raw_en.items()} != ENGLISH_SHA:
        raise ValueError("unrecognized English base-game tables")
    en, ua = map(parse_tables, (raw_en, raw_ua))
    texts, held = merge_tables(en, ua)
    ui = subprocess.check_output([tar, "-xOf", str(f4ua.resolve()), "Interface/Translate_en.txt"])
    check_voice_assets(data / "Fallout4 - Voices.ba2")
    with (data / "Fallout4.esm").open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as master:
        if sha(master) != MASTER_SHA:
            raise ValueError("unrecognized Fallout4.esm")
        texts, corrections = editor_texts(master, en, texts)
        plugin, mapping, stats = build_plugin(master, en, ua, texts, held, corrections, stock_mq101=stock_mq101 or phase51)
        if phase51 and sha(plugin) != "b0519160522c69cc55d783ee009b281324c763a02056bb753689e9f6b0cfac79":
            raise ValueError("unexpected Phase 5.1 baseline ESP")
        if fix_game_warnings:
            base_texts = texts
            texts, reviewed, report = phase511.apply_text(en, base_texts, mapping)
            for kind, stock_values in en.items():
                # The table digests were authenticated above. The pinned English
                # release contains a small number of legacy code-page strings.
                original = {key: phase511.stock_text(raw) for key, raw in stock_values.items()}
                delivered = {key: raw.decode("utf-8") for key, raw in texts[kind].items()}
                compare(original, delivered, kind=kind)
            corrections.update(reviewed)
            held = held.difference(reviewed)
            plugin, mapping, stats = build_plugin(master, en, ua, texts, held, corrections,
                                                  stock_mq101=True, selection_texts=base_texts)
            stats["reviewed_fields"] = report
            validate_missing_targets(master, game_repairs)
            plugin = repair_game_fields(plugin, game_repairs)
            stats["game_field_repairs"] = [
                dict(form_id=f"{r.form:08X}", signature=r.signature.decode(), field=r.field.decode(),
                     occurrence=r.occurrence, before_sha256=sha(r.before), after_sha256=sha(r.after),
                     evidence=r.evidence, **(dict(script=r.script.decode(), property=r.property_name.decode(),
                     property_ordinal=r.property_ordinal, expected=r.before.hex(), corrected=r.after.hex(), risk=r.risk,
                     runtime=r.runtime) if isinstance(r, UnusedObjectBinding) else {})) for r in game_repairs]
        stat_names = phase51_ui.misc_stats(master, en, texts) if phase51 else None
    archive, ui_stats = archive_resources(stock, ui, texts, menu_text=menu_text, phase51_stats=stat_names,
                                          additional_ui=captions_for if fix_game_warnings else None)
    if phase51:
        with stock.open("rb") as stream:
            rows = {row[0]: row for row in ba2_directory(stream)}
            ui_stats["fonts"] = ui_font_audit.audit(extract(stream, rows[b"interface/fonts_en.swf"]),
                                                    extract(stream, rows[b"interface/fontconfig.txt"]), f4ua, tar)
        ui_stats["engine_stat_labels"] = len(stat_names)
    artifacts = {PLUGIN: plugin, ARCHIVE: archive}
    stats.update(interface=ui_stats, editor_corrections=dict(Counter(corrections.values())),
                 shared=sum(len(en[k].keys() & ua[k].keys()) for k in en),
                 english_only=sum(len(en[k].keys() - ua[k].keys()) for k in en),
                 f4ua_only=sum(len(ua[k].keys() - en[k].keys()) for k in en),
                 format_holds=[f"{kind}:{key:08X}" for kind, key in sorted(held)],
                 changed_in_package=sum(value != texts[k][key] for k in en for key, value in en[k].items()),
                 files={name: {"sha256": sha(blob), "bytes": len(blob)} for name, blob in artifacts.items()})
    return artifacts, mapping, stats


def install_new(destination, blob):
    tmp = tempfile.NamedTemporaryFile(dir=destination.parent, prefix="f4ua-", suffix=".tmp", delete=False)
    temporary = Path(tmp.name)
    try:
        with tmp:
            tmp.write(blob)
        if os.name == "nt":
            temporary.rename(destination)
        else:
            os.link(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def install(files, data, *, backup_root=None, refresh_matching=False):
    # The legacy PS5 authoring workflow also needs the platform-suffixed copy.
    payload = {**files, PLAYSTATION_ARCHIVE: files[ARCHIVE]}
    return install_payload(payload, data, backup_root=backup_root, refresh_matching=refresh_matching)


def install_payload(files, data, *, backup_root=None, refresh_matching=False, after_install=None,
                    previous_hashes=None):
    # All targets share a destination lock, including when their filename sets overlap.
    lock = data / ".f4ua-install.lock"
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_TEMPORARY", 0)
    try:
        descriptor = os.open(lock, flags)
    except FileExistsError as exc:
        raise ValueError(f"Installation lock already exists at {lock}") from exc
    try:
        return stage_files(files, data, backup_root, refresh_matching=refresh_matching,
                           after_install=after_install, previous_hashes=previous_hashes)
    finally:
        os.close(descriptor)
        if os.name != "nt":
            lock.unlink()


def stage_files(files, data, backup_root, *, refresh_matching=False, after_install=None,
                    previous_hashes=None):
    # Check every destination before writing any of them.
    previous = {}
    for name, blob in files.items():
        destination = data / name
        if destination.is_symlink():
            raise ValueError(f"Different file at {destination} (symbolic link). Installation stopped.")
        old = destination.read_bytes() if destination.exists() else None
        allowed = KNOWN_INSTALLS.get(name, ()) if previous_hashes is None else previous_hashes.get(name, ())
        if old is not None and old != blob and sha(old) not in allowed:
            raise ValueError(f"Different file at {destination} (SHA-256 {sha(old)}). Installation stopped.")
        previous[destination] = old
    content_changed = any(old != files[path.name] for path, old in previous.items())
    backup = None
    if content_changed and backup_root is not None:
        backup_root.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix="before-", dir=backup_root))
        before = {}
        for path, old in previous.items():
            before[path.name] = sha(old) if old is not None else None
            if old is not None:
                copy = backup / path.name
                write_atomic(copy, old)
                if file_sha(copy) != before[path.name]:
                    raise ValueError(f"Backup readback failed at {copy}")
        snapshot = dict(destination=str(data.resolve()), before=before,
                        installed={n: sha(blob) for n, blob in files.items()})
        write_atomic(backup / "install.json", json.dumps(snapshot, indent=2).encode())
        print(f"Pre-install backup: {backup}", flush=True)
    written = []
    try:
        for destination, old in previous.items():
            blob = files[destination.name]
            if old == blob and not refresh_matching:
                continue
            if old is None:
                try:
                    install_new(destination, blob)
                except FileExistsError:
                    if not refresh_matching and destination.read_bytes() == blob:
                        continue
                    raise
            else:
                if destination.is_symlink():
                    raise ValueError(f"Different file at {destination} (symbolic link). Installation stopped.")
                current = destination.read_bytes()
                if current == blob and not refresh_matching:
                    continue
                if current != old:
                    raise ValueError(f"Different file at {destination}. Installation stopped.")
                write_atomic(destination, blob)
            if old != blob:
                written.append(destination)
        for name, blob in files.items():
            if file_sha(data / name) != sha(blob):
                raise ValueError(f"Staged file mismatch at {data / name}")
        # Keep the Data lock and rollback snapshot until the final profile step
        # succeeds, including an install whose game files were already current.
        if after_install is not None:
            after_install()
    except BaseException as error:
        failures = []
        for destination in reversed(written):
            try:
                if destination.is_symlink() or not destination.is_file():
                    raise ValueError("destination disappeared or became a symbolic link")
                if destination.read_bytes() != files[destination.name]:
                    raise ValueError("destination changed outside the installer")
                if previous[destination] is None:
                    destination.unlink()
                else:
                    write_atomic(destination, previous[destination])
                    if destination.read_bytes() != previous[destination]:
                        raise ValueError("rollback readback failed")
            except (OSError, ValueError) as rollback_error:
                failures.append(f"{destination}: {rollback_error}")
        if failures:
            raise ValueError(f"Install failed: {error}; rollback incomplete; "
                             f"backup={backup}; " + "; ".join(failures)) from error
        raise
    return backup


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("build", "verify", "install"))
    p.add_argument("--data", type=Path, default=os.environ.get("F4UA_DATA", DEFAULT_DATA))
    p.add_argument("--install-to", type=Path, metavar="DIRECTORY",
                   help="destination for the install action (defaults to --data)")
    p.add_argument("--archive", type=Path, default=ROOT.parent / "F4UA.7z")
    p.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"))
    p.add_argument("--stock-mq101", action="store_true",
                   help="use the master's prologue quest and dialogue for the Vault 111 gate retest")
    p.add_argument("--menu-text", action="store_true",
                   help="embed F4UA labels in the two stock menus for the private PlayStation test")
    p.add_argument("--phase51", action="store_true",
                   help="build the PS5 UI and terminal candidate with the stock MQ101 workaround")
    p.add_argument("--fix-game-warnings", action="store_true", help="use the experimental Phase 5.1.1 candidate")
    p.add_argument("--without-game-field-repairs", action="store_true",
                   help="build the localized warning candidate with stock gameplay fields")
    args = p.parse_args()
    if args.without_game_field_repairs and not args.fix_game_warnings:
        p.error("--without-game-field-repairs requires --fix-game-warnings")
    if args.install_to is not None and args.action != "install":
        p.error("--install-to requires the install action")
    destination = args.install_to or args.data
    if args.action == "install" and not destination.is_dir():
        p.error(f"installation directory does not exist: {destination}")
    files, mapping, stats = generate(args.data, args.archive, args.tar,
                                     stock_mq101=args.stock_mq101, menu_text=args.menu_text, phase51=args.phase51,
                                     fix_game_warnings=args.fix_game_warnings,
                                     game_repairs=() if args.without_game_field_repairs else APPROVED)
    directory = BUILD / "stock-mq101" if args.stock_mq101 else BUILD
    if args.menu_text:
        directory = directory / "menu-text"
    if args.phase51:
        directory = BUILD / "phase51"
    if args.fix_game_warnings:
        directory = BUILD / "phase511"
        if args.without_game_field_repairs:
            directory /= "localization-only"
    summary = json.dumps(stats, indent=2, sort_keys=True) + "\n"
    products = dict(files, **{"base-mapping.csv": mapping, "base-summary.json": summary.encode()})
    if args.phase51 or args.fix_game_warnings:
        products[PLAYSTATION_ARCHIVE] = files[ARCHIVE]
    if args.fix_game_warnings:
        manifest = {name: sha(products[name]) for name in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE)}
        products["sha256.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        changes = dict(localization=stats["reviewed_fields"], inherited_game_fields=stats["game_field_repairs"])
        products["record-changes.json"] = (json.dumps(changes, indent=2) + "\n").encode()
    for name, blob in products.items():
        path = directory / name
        if args.action == "build":
            write_atomic(path, blob)
        if path.read_bytes() != blob:
            raise ValueError(f"Rebuild mismatch at {path}")
    if args.action == "install":
        install(files, destination)
        print(f"Verified {PLUGIN}, {ARCHIVE} and {PLAYSTATION_ARCHIVE} in {destination}")
    if args.phase51 or args.fix_game_warnings:
        print(json.dumps(stats["files"], indent=2))
        print(f"Font and label audit: {directory / 'base-summary.json'}")
    else:
        print(summary)


if __name__ == "__main__":
    main()
