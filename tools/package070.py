"""Package the verified private H3 for 0.7.0 without changing its three tested files."""
import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import zipfile

from tools import current_package, phase4326, phase54 as pkg, ps4_diagnostics, ps4_h3 as h3
from tools import unified_archive
from tools.phase12_inputs import sha
from tools.run_profile import child, directory, regular, require

LABEL = "release070-h3"
ZIP = "pc/F4UA-0.7.0.zip"


def products(parent, archive2):
    original = h3.products(parent)
    phase4326.verify(directory(parent, h3.H3), original)
    payload = {name: original[h3.DATA + name] for name in pkg.NAMES["ps5"]}
    sources = {name: sha(blob) for name, blob in payload.items()}
    general = payload[pkg.ARCHIVE]
    require(archive2.is_absolute() and archive2.name.lower() == "archive2.exe",
            "expected absolute path to CK Archive2.exe")
    xbox = pkg.build_xbox_archive(general, regular(archive2))
    require(unified_archive.decode(xbox)[1] == unified_archive.decode(general)[1],
            "Xbox contents differ from H3")
    payload[pkg.XBOX_ARCHIVE] = xbox
    files = {h3.DATA + name: blob for name, blob in payload.items()}
    files[ZIP] = pkg.mod_manager_zip(payload)
    with zipfile.ZipFile(io.BytesIO(files[ZIP])) as package:
        require(package.namelist() == list(pkg.NAMES["pc"]) and
                all(package.read(name) == payload[name] for name in pkg.NAMES["pc"]),
                "unexpected PC ZIP contents")
    report = dict(case=LABEL, private=True, version="0.7.0", source=h3.H3, source_sha256=sources,
                  sha256={name: sha(blob) for name, blob in files.items()})
    files["manifest.json"] = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{sha(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


def run(action, archive2):
    build = directory(pkg.ROOT, "build")
    parent = directory(build, "phase4")
    files = products(parent, archive2)
    ps4_diagnostics.finish_control(parent, child(parent, LABEL), files, action)
    meta, current = current_package.read_current(directory(build, "current"))
    expected = {name: files[h3.DATA + name] for name in current_package.ALL}
    require(meta["package"] == LABEL and current == expected and
            meta["previous"] == json.loads(files["manifest.json"])["source_sha256"],
            "current package differs from release candidate")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("build", "verify"))
    data = Path(os.environ.get("F4UA_DATA", pkg.DEFAULT_DATA))
    parser.add_argument("--archive2", type=Path, default=data.parent / "Tools/Archive2/Archive2.exe")
    args = parser.parse_args()
    try:
        run(args.action, args.archive2)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"0.7.0 packaging stopped: {exc}\n")
