"""Build, verify or stage the separate base-game candidate for an unpublished PS5 test."""
import argparse
import json
import mmap
import os
from pathlib import Path
import subprocess
import tempfile

from tools.base_assets import archive_resources, merge_tables
from tools.base_plugin import build_plugin
from tools.install_phase12 import DEFAULT_DATA
from tools.phase12 import ARCHIVE_SHA, ENGLISH_SHA, MASTER_SHA, ROOT, check_voice_assets, write_atomic
from tools.phase12_inputs import base_tables, file_sha, parse_tables, sha

PLUGIN = "F4UABase.esp"
ARCHIVE = "F4UABase - Main.ba2"
PLAYSTATION_ARCHIVE = "F4UABase - Main_ps.ba2"
BUILD = ROOT / "build"


def generate(data, f4ua, tar):
    stock = data / "Fallout4 - Interface.ba2"
    if file_sha(f4ua) != ARCHIVE_SHA:
        raise ValueError("F4UA archive SHA-256 differs from reviewed input")
    raw_en, raw_ua = base_tables(stock, f4ua, tar)
    if {kind: sha(blob) for kind, blob in raw_en.items()} != ENGLISH_SHA:
        raise ValueError("unrecognized English base-game tables")
    en, ua = map(parse_tables, (raw_en, raw_ua))
    texts, held = merge_tables(en, ua)
    ui = subprocess.check_output([tar, "-xOf", str(f4ua.resolve()), "Interface/Translate_en.txt"])
    archive, ui_stats = archive_resources(stock, ui, texts)
    check_voice_assets(data / "Fallout4 - Voices.ba2")
    with (data / "Fallout4.esm").open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as master:
        if sha(master) != MASTER_SHA:
            raise ValueError("unrecognized Fallout4.esm")
        plugin, mapping, stats = build_plugin(master, en, ua, texts, held)
    artifacts = {PLUGIN: plugin, ARCHIVE: archive}
    stats.update(interface=ui_stats, shared=sum(len(en[k].keys() & ua[k].keys()) for k in en),
                 english_only=sum(len(en[k].keys() - ua[k].keys()) for k in en),
                 f4ua_only=sum(len(ua[k].keys() - en[k].keys()) for k in en),
                 format_holds=[f"{kind}:{key:08X}" for kind, key in sorted(held)],
                 changed_in_package=sum(value != texts[k][key] for k in en for key, value in en[k].items()),
                 files={name: {"sha256": sha(blob), "bytes": len(blob)} for name, blob in artifacts.items()})
    return artifacts, mapping, stats


def install(files, data):
    # The CK upload dialog looks for a platform suffix on the archive filename.
    # The General archive contains only text, so both authoring copies use the verified bytes.
    files = {**files, PLAYSTATION_ARCHIVE: files[ARCHIVE]}
    # Check every destination before writing any of them.
    for name, blob in files.items():
        destination = data / name
        if destination.exists() and destination.read_bytes() != blob:
            raise ValueError(f"Different file at {destination}. Installation stopped.")
    for name, blob in files.items():
        destination = data / name
        if not destination.exists():
            with tempfile.NamedTemporaryFile(dir=data, prefix="f4ua-", suffix=".tmp", delete=False) as tmp:
                temporary = Path(tmp.name)
                try:
                    tmp.write(blob)
                    tmp.close()
                    try:
                        if os.name == "nt":
                            temporary.rename(destination)
                        else:
                            os.link(temporary, destination)
                    except FileExistsError:
                        pass
                finally:
                    tmp.close()
                    temporary.unlink(missing_ok=True)
        if destination.read_bytes() != blob:
            raise ValueError(f"Staged file mismatch at {destination}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("build", "verify", "install"))
    p.add_argument("--data", type=Path, default=os.environ.get("F4UA_DATA", DEFAULT_DATA))
    p.add_argument("--archive", type=Path, default=ROOT.parent / "F4UA.7z")
    p.add_argument("--tar", default=os.environ.get("F4UA_TAR", "tar"))
    args = p.parse_args()
    files, mapping, stats = generate(args.data, args.archive, args.tar)
    summary = json.dumps(stats, indent=2, sort_keys=True) + "\n"
    products = dict(files, **{"base-mapping.csv": mapping, "base-summary.json": summary.encode()})
    for name, blob in products.items():
        path = BUILD / name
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
