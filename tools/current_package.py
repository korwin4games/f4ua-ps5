"""Publish one verified CK payload. The installer consumes only build/current."""
import json
import os
from pathlib import Path
import re
import tempfile

from tools import base_port, phase54 as pkg, run_profile as rp
from tools.phase12_inputs import sha
from tools.run_profile import child, directory, regular, require

CORE = {pkg.PLUGIN, pkg.ARCHIVE, pkg.PLAYSTATION_ARCHIVE}
ALL = CORE | {pkg.XBOX_ARCHIVE}


def validate(hashes):
    require(isinstance(hashes, dict) and set(hashes) <= ALL and
            all(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) for v in hashes.values()),
            "invalid package hashes")
    return hashes


def read_current(root):
    require({p.name for p in root.iterdir()} == {"Data", "manifest.json"}, "unexpected package layout")
    data = directory(root, "Data")
    meta = json.loads(regular(root / "manifest.json").read_bytes())
    hashes = validate(meta["sha256"])
    validate(meta["previous"])
    require(meta["format"] == 1 and isinstance(meta["package"], str) and
            set(hashes) in (CORE, ALL) and {p.name for p in data.iterdir()} == set(hashes),
            "incomplete or unexpected package")
    files = {}
    for name, digest in hashes.items():
        blob = regular(data / name).read_bytes()
        require(blob and sha(blob) == digest, f"package checksum mismatch: {name}")
        files[name] = blob
    return meta, files


def publish(build, label, payload, previous=None):
    """Switch the complete directory under the same lock as installation."""
    require(set(payload) in (CORE, ALL), "incomplete CK payload")
    meta = dict(format=1, package=label, previous=validate(previous or {}),
                sha256={k: sha(v) for k, v in payload.items()})
    state = directory(build, "profile-state", create=True)
    with rp.lock(state), tempfile.TemporaryDirectory(dir=build) as tmp:
        current = child(build, "current")
        stage = Path(tmp) / "next"
        old = child(build, ".current-previous")
        require(not old.exists(), f"review interrupted package switch: {old}")
        (stage / "Data").mkdir(parents=True)
        for name, blob in payload.items():
            (stage / "Data" / name).write_bytes(blob)
        (stage / "manifest.json").write_text(json.dumps(meta, sort_keys=True, indent=2), encoding="utf-8")
        require(read_current(stage) == (meta, payload), "current package readback failed")
        if current.exists():
            if read_current(directory(build, "current"))[0] == meta:
                print("Already ready for install.cmd:", label, current / "Data")
                return
            current.rename(old)
        try:
            stage.rename(current)
        except BaseException:
            if old.exists():
                old.rename(current)
            raise
        if old.exists():
            old.rename(Path(tmp) / "previous")
    print("Ready for install.cmd:", label, current / "Data")


def install(build, data):
    state = directory(build, "profile-state", create=True)
    with rp.lock(state):
        meta, payload = read_current(directory(build, "current"))
        require(data.is_absolute() and data.name.lower() == "data" and data.is_dir(),
                "select the installed Fallout 4 Data directory")
        data = directory(data.parent, data.name)
        require(not data.resolve().is_relative_to(build.resolve()), "game Data must be outside build")
        for path in (data.parent / "Fallout4.exe", data.parent / "CreationKit.exe", data / "Fallout4.esm"):
            require(path.is_file(), f"missing {path}")
        rp.idle()
        require(not child(state, "pending.json").exists(), "pending profile transaction")
        receipt = child(state, "ck-installed.json")
        last = {}
        dest = str(data.resolve())
        if receipt.exists():
            prior = json.loads(regular(receipt).read_bytes())
            if prior["destination"] == dest:
                last = validate(prior["sha256"])
        allowed = {}
        for name in payload:
            path = child(data, name)
            if path.exists():
                regular(path)
            allowed[name] = set(base_port.KNOWN_INSTALLS.get(name, ()))
            for known in (last, meta["previous"]):
                if name in known:
                    allowed[name].add(known[name])

        def save_receipt():
            record = dict(destination=dest, sha256={**last, **meta["sha256"]})
            rp.write(receipt, json.dumps(record, sort_keys=True).encode())

        backup = directory(build, "ck-backups", create=True)
        base_port.install_payload(payload, data, backup_root=backup, previous_hashes=allowed,
                                  after_install=save_receipt)
        print("Installed", meta["package"], data)
        print("Creation Kit:", data.parent / "CreationKit.exe")


def main():
    try:
        install(directory(pkg.ROOT, "build"), Path(os.environ.get("F4UA_DATA", pkg.DEFAULT_DATA)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"Installation stopped: {exc}") from exc


if __name__ == "__main__":
    main()
