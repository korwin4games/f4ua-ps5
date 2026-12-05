"""Build, verify or stage the separate base-game candidate for an unpublished PS5 test."""
import argparse
from collections import Counter
import json
import mmap
import os
from pathlib import Path
import subprocess
import tempfile

from tools.base_assets import archive_resources, merge_tables
from tools.base_plugin import build_plugin
from tools.base_records import editor_texts
from tools.install_phase12 import DEFAULT_DATA
from tools.phase12 import ARCHIVE_SHA, ENGLISH_SHA, MASTER_SHA, ROOT, check_voice_assets, write_atomic
from tools.phase12_inputs import base_tables, file_sha, parse_tables, sha

PLUGIN = "F4UABase.esp"
ARCHIVE = "F4UABase - Main.ba2"
PLAYSTATION_ARCHIVE = "F4UABase - Main_ps.ba2"
BUILD = ROOT / "build"
PREVIOUS_ARCHIVE_SHA = "53036c77af0239cb5c484581a59c51fc26d9891339750c7508246b38b9e3aec6"
DICTIONARY_ARCHIVE_SHA = "6f3b3b28058181b73e95d5f6e6fe046ada7101a77af25aa0709c97c05d0ed1d8"
MENU_ARCHIVE_SHA = "1dc619157d8f33b37592de8e5e928cf7d4b1ec2a2a06ad239da359c7ca269292"
KNOWN_INSTALLS = {
    PLUGIN: {"86b9ffe040e8ef90f40f35ba22f24c1a177ddf7e19b6de5ef38c4dacad2827e9",
             "120a285ef986dc290269a26880fdd121f31605c8e78ccac5a4fd0df980b84612",
             "b0519160522c69cc55d783ee009b281324c763a02056bb753689e9f6b0cfac79"},
    ARCHIVE: {PREVIOUS_ARCHIVE_SHA, DICTIONARY_ARCHIVE_SHA, MENU_ARCHIVE_SHA},
    PLAYSTATION_ARCHIVE: {PREVIOUS_ARCHIVE_SHA, DICTIONARY_ARCHIVE_SHA, MENU_ARCHIVE_SHA},
}


def generate(data, f4ua, tar, *, stock_mq101=False, menu_text=False):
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
        plugin, mapping, stats = build_plugin(master, en, ua, texts, held, corrections, stock_mq101=stock_mq101)
    archive, ui_stats = archive_resources(stock, ui, texts, menu_text=menu_text)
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


def install(files, data):
    # The CK upload dialog looks for a platform suffix on the archive filename.
    # Both authoring copies use the verified General archive.
    files = {**files, PLAYSTATION_ARCHIVE: files[ARCHIVE]}
    # Check every destination before writing any of them.
    previous = {}
    for name, blob in files.items():
        destination = data / name
        old = destination.read_bytes() if destination.exists() else None
        if old == blob:
            continue
        if old is not None and sha(old) not in KNOWN_INSTALLS[name]:
            raise ValueError(f"Different file at {destination}. Installation stopped.")
        previous[destination] = old
    written = []
    try:
        for destination, old in previous.items():
            blob = files[destination.name]
            if old is None:
                try:
                    install_new(destination, blob)
                except FileExistsError:
                    if destination.read_bytes() == blob:
                        continue
                    raise
            else:
                current = destination.read_bytes()
                if current == blob:
                    continue
                if current != old:
                    raise ValueError(f"Different file at {destination}. Installation stopped.")
                write_atomic(destination, blob)
            written.append(destination)
        for name, blob in files.items():
            if (data / name).read_bytes() != blob:
                raise ValueError(f"Staged file mismatch at {data / name}")
    except (OSError, ValueError):
        for destination in reversed(written):
            if destination.read_bytes() == files[destination.name]:
                if previous[destination] is None:
                    destination.unlink()
                else:
                    write_atomic(destination, previous[destination])
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("build", "verify", "install"))
    p.add_argument("--data", type=Path, default=os.environ.get("F4UA_DATA", DEFAULT_DATA))
    p.add_argument("--archive", type=Path, default=ROOT.parent / "F4UA.7z")
    p.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"))
    p.add_argument("--stock-mq101", action="store_true",
                   help="use the master's prologue quest and dialogue for the Vault 111 gate retest")
    p.add_argument("--menu-text", action="store_true",
                   help="embed F4UA labels in the two stock menus for the private PlayStation test")
    args = p.parse_args()
    files, mapping, stats = generate(args.data, args.archive, args.tar,
                                     stock_mq101=args.stock_mq101, menu_text=args.menu_text)
    directory = BUILD / "stock-mq101" if args.stock_mq101 else BUILD
    if args.menu_text:
        directory = directory / "menu-text"
    summary = json.dumps(stats, indent=2, sort_keys=True) + "\n"
    products = dict(files, **{"base-mapping.csv": mapping, "base-summary.json": summary.encode()})
    for name, blob in products.items():
        path = directory / name
        if args.action == "build":
            write_atomic(path, blob)
        if path.read_bytes() != blob:
            raise ValueError(f"Rebuild mismatch at {path}")
    if args.action == "install":
        install(files, args.data)
        print(f"Verified {PLUGIN}, {ARCHIVE} and {PLAYSTATION_ARCHIVE} in {args.data}")
    print(summary)


if __name__ == "__main__":
    main()
