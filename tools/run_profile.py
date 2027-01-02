"""Run one pinned Fallout 4 profile in an isolated Steam test environment."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import csv
import io
import json
import os
from pathlib import Path
import stat
import re
import subprocess
import sys
import tempfile
import time
import uuid

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import phase42, phase4321, phase54, unified_archive, phase4_audit as audit
from tools.cleanup import plain
from tools.phase12_inputs import file_sha, sha

RUNTIMES = ("vanilla", "full")
BASE = {phase54.PLUGIN: phase54.SAFE_ESP_SHA, phase54.ARCHIVE: phase54.GENERAL_SHA}
WW, CW, VT = [phase4321.PACKAGES[k] for k in ("workshop01", "workshop02", "workshop03")]
WW = {k.replace("WastelandPilot", "Wasteland"): v for k, v in WW.items()}
PROFILES = {
    "clean": {},
    "base-066": {**BASE, phase54.PLUGIN: phase42.BASE_ESP_SHA},
    "base-070": BASE,
    "wasteland-070": {**BASE, **WW},
    "workshop-all": {**BASE, **WW, **CW, **VT},
}
PROBE = "F4UAGlyphProbe.esp"
PROFILES["glyph-test"] = {**BASE, PROBE: "generated-from-pinned-master"}
WORKSHOP_PATCH = "candidate"
H3 = "baseline"
PROFILES[H3] = {key: "verified-h3" for key in BASE}
PERKS = "perks-070"
CANDIDATE = "candidate-070"
UNIFIED = "unified-070"
PROFILES[UNIFIED] = {**BASE, phase54.ARCHIVE: "generated-from-pinned-archives"}
PROFILES[CANDIDATE] = {key: "generated-from-unified" for key in PROFILES[UNIFIED]}
PROFILES[PERKS] = {key: "verified-perks-package" for key in PROFILES[UNIFIED]}
PROFILES[WORKSHOP_PATCH] = {key: "verified-workshop-patch" for key in PROFILES[UNIFIED]}
CONTENT = "UserDownloadedContent.txt"
CONFIG = {CONTENT: "local", "plugins.txt": "local", "loadorder.txt": "local", "Fallout4.ini": "documents",
          "Fallout4Prefs.ini": "documents", "Fallout4Custom.ini": "documents"}
ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def child(parent, name):
    path = parent / name
    if os.path.lexists(path):
        info = plain(path)
        require(not stat.S_ISDIR(info.st_mode) or not os.path.ismount(path), f"mounted directory: {path}")
    return path


def directory(parent, name, create=False):
    path = child(parent, name)
    if create:
        path.mkdir(exist_ok=True)
    require(path.is_dir(), f"missing directory: {path}")
    return path


def regular(path):
    info = plain(path)
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"expected private file: {path}")
    return path


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temp.unlink()
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def lock(state):
    path = child(state, "runner.lock")
    with path.open("a+b") as handle:
        regular(path)
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def idle():
    if os.name != "nt":
        return
    output = subprocess.check_output([str(Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"),
                                      "/FO", "CSV", "/NH"])
    names = {row[0].lower() for row in csv.reader(io.StringIO(output.decode("mbcs", "replace"))) if row}
    require("tasklist.exe" in names, "cannot confirm process list")
    busy = [n for n in names if n.startswith(("fallout4", "creationkit", "fo4edit", "xedit", "fo4dump"))]
    require(not busy, f"close game and editors first: {busy}")


def known_folders():
    """Read Windows folder locations without modifying system settings."""
    require(os.name == "nt", "actual game sessions require Windows")
    import ctypes
    result = {}
    for key, csidl, suffix in (("local", 28, "Fallout4"), ("documents", 5, "My Games/Fallout4")):
        buf = ctypes.create_unicode_buffer(32768)
        require(not ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf), "known folder lookup")
        actual = Path(buf.value)
        for part in Path(suffix).parts:
            actual = directory(actual, part)
        actual = actual.resolve(strict=True)
        result[key] = actual
    return result


def managed_paths(paths):
    for key, folder in known_folders().items():
        require(folder.name.casefold() == "fallout4" and folder.is_dir(), "unexpected known folder")
        paths[key] = folder
    paths["managed"] = True
    return paths


def save_dir(paths):
    return directory(paths["documents"], "F4UA-Test" if paths.get("managed") else "Saves")


def isolated(paths):
    for key, actual in known_folders().items():
        require(actual == paths[key], f"Windows {key} must already resolve to {paths[key]}")
    saves = save_dir(paths)
    if saves.exists():
        require(saves.is_dir(), "unexpected Saves")
        for path in saves.iterdir():
            regular(path)


def locations(build, runtime):
    require(runtime in RUNTIMES, "unknown runtime")
    game = directory(directory(build, "runtime"), runtime)
    private = directory(directory(build, "profiles"), "isolated")
    return {"game": game, "data": directory(game, "Data"),
            **{k: directory(private, k) for k in ("documents", "local")}}


def targets(paths, profile):
    return {k: child(paths[CONFIG.get(k, "data")], k) for k in (*CONFIG, *PROFILES[profile])}


def stock(game, runtime):
    data = directory(game, "Data")
    files = {p.name.lower(): p for p in data.iterdir()}
    require(not any(k.startswith("f4ua") for k in files), "expected clean Data without F4UA files")
    masters = [audit.BASE] + (list(audit.MODULES.values()) if runtime == "full" else [])
    require({k for k in files if k.endswith((".esp", ".esm"))} == {m.lower() for m in masters},
            "unexpected or missing plugins")
    for name in masters:
        plain(files[name.lower()])
    graph = audit.master_graph(files, masters)
    require(graph[audit.BASE]["sha256"] == phase42.MASTER_SHA, "unknown base master")
    exe = child(game, "Fallout4.exe")
    require(stat.S_ISREG(plain(exe).st_mode), "invalid executable")
    geometry = {}
    pending = [data]
    while pending:
        for path in pending.pop().iterdir():
            info = plain(path)
            if stat.S_ISDIR(info.st_mode):
                require(not os.path.ismount(path), "mounted Data subtree")
                pending.append(path)
            elif path.suffix.lower() in (".csg", ".cdx", ".esl"):
                geometry[path.relative_to(data).as_posix().lower()] = file_sha(path)
    count = 2 if runtime == "vanilla" else 12
    require(sum(k.endswith((".csg", ".cdx")) for k in geometry) == count
            and all(any(k.endswith(ext) for k in geometry) for ext in (".csg", ".cdx")),
            "unexpected geometry set")
    return dict(masters=graph, exe=file_sha(exe), geometry=geometry)


def save_files(folder):
    result = {}
    for path in folder.iterdir():
        require(path.suffix.lower() in (".fos", ".bak", ".tmp"), f"unexpected save entry: {path}")
        result[path.name] = file_sha(regular(path))
    return result


def validate_seed(folder):
    seeds = child(folder, "seed")
    return save_files(seeds) if seeds.exists() else {}


def archive_saves(paths, backup):
    saves = save_dir(paths)
    destination = directory(backup, "saves", True)
    for name, digest in save_files(saves).items():
        target = child(destination, name)
        if not target.exists():
            write(target, (saves / name).read_bytes())
        require(current(target) == current(saves / name) == digest, "save archive mismatch")
        (saves / name).unlink()


def managed_ini(value):
    """Set the private relative save path without editing a user's original INI in place."""
    bom, enc, text = phase54.pc_profile.decode(value)
    require("\x00" not in text, "unrecognized INI encoding")
    lines = text.splitlines()
    general = [i for i, line in enumerate(lines) if line.strip().lower() == "[general]"]
    require(len(general) <= 1, "duplicate General section")
    key = "sLocalSavePath=F4UA-Test\\"
    lines = [line for line in lines if line.partition("=")[0].strip().lower() != "slocalsavepath"]
    if general:
        idx = next(i for i, line in enumerate(lines) if line.strip().lower() == "[general]")
        lines.insert(idx + 1, key)
    else:
        lines.extend(["[General]", key])
    return bom + ("\r\n".join(lines) + "\r\n").encode(enc)


def glyph_probe(master):
    from tools import poc, phase12_records as records
    from tools.phase4324 import GLYPHS
    require(file_sha(master) == phase42.MASTER_SHA, "unexpected probe master")
    original = poc.master_record(master)
    label = (GLYPHS + " " + GLYPHS.lower() + " '’ʼ").encode() + b"\0"
    header = records.pack_record(b"TES4", *records.plugin_header(2))
    plugin = poc.write_probe(header, b"MISC" + bytes(12), records.inline_header(original[0]), original[1], label)
    poc.verify_against_master(plugin, original, label)
    return plugin


def check_dependencies(folder, seeds, sources):
    if not seeds:
        return
    reviewed = json.loads(regular(child(folder, "seed.json")).read_text(encoding="utf-8-sig"))
    require(isinstance(reviewed, dict) and reviewed.keys() == seeds.keys(), "seed inventory mismatch")
    active = sources["loadorder.txt"].decode("ascii").splitlines()
    for name, digest in seeds.items():
        item = reviewed[name]
        require(item["sha256"] == digest and isinstance(item["plugins"], list), "seed hash mismatch")
        require(item["plugins"] and item["plugins"][0] == audit.BASE and
                item["plugins"] == [p for p in active if p in item["plugins"]], "incompatible seed plugins")


def unified_pc(build):
    artifacts = directory(build, "artifacts")
    base = child(directory(artifacts, "base-070"), phase54.ARCHIVE)
    dlc = child(directory(artifacts, "dlc"), unified_archive.DLC_ARCHIVE)
    return unified_archive.wasteland(base.read_bytes(), dlc.read_bytes())


def candidate_pc(build):
    from tools import integrated070
    base = directory(directory(build, "artifacts"), "base-070")
    return integrated070.pc_payload(child(base, phase54.PLUGIN).read_bytes(), unified_pc(build))


def perks_pin(build):
    from tools.perks070 import RC1
    folder = directory(directory(build, "profiles"), PERKS)
    config = json.loads(regular(child(folder, "package.json")).read_text(encoding="utf-8-sig"))
    run, digest = config["run"], config["pc_sha256"]
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,48}", run) and re.fullmatch(r"[a-f0-9]{64}", digest),
            "bad perk package pin")
    return run, {phase54.PLUGIN: RC1[phase54.PLUGIN], phase54.ARCHIVE: digest}, config["manifest_sha256"]


def perks_pc(build):
    from tools import perks070
    run, hashes, manifest_digest = perks_pin(build)
    archive_root = directory(build, "artifacts")
    if child(archive_root, "inputs").exists() and child(directory(archive_root, "inputs"), "perk-control").exists():
        package = directory(directory(archive_root, "inputs"), "perk-control")
    else:
        package = directory(directory(build, "phase4"), "perks070-" + run)
    data = directory(directory(package, "ck"), "Data")
    result = {}
    for name, digest in hashes.items():
        blob = regular(child(data, name)).read_bytes()
        require(sha(blob) == digest, f"unverified perk package: {name}")
        result[name] = blob
    manifest = regular(child(package, "manifest.json")).read_bytes()
    require(sha(manifest) == manifest_digest, "perk manifest drift")
    perks070.check_delta(candidate_pc(build)[phase54.ARCHIVE], result[phase54.ARCHIVE])
    perks070.verify_fields(result[phase54.ARCHIVE], json.loads(manifest)["fields"])
    return result


def workshop_pin(build):
    from tools.workshop071 import SOURCE
    folder = directory(directory(build, "profiles"), WORKSHOP_PATCH)
    pin = json.loads(regular(folder / "package.json").read_text(encoding="utf-8-sig"))
    require(all(re.fullmatch(r"[0-9a-f]{64}", pin[key]) for key in ("pc_sha256", "manifest_sha256")),
            "invalid Workshop pin")
    return {phase54.PLUGIN: SOURCE[phase54.PLUGIN], phase54.ARCHIVE: pin["pc_sha256"]}, pin["manifest_sha256"]


def workshop_baseline(build):
    from tools.workshop071 import SOURCE, source
    parent = directory(build, "artifacts")
    manifest = child(directory(parent, "baseline"), "manifest.json")
    version = json.loads(regular(manifest).read_bytes()).get("version") if manifest.exists() else None
    if version == "0.8.0":
        from tools.cell081 import source as released080
        return released080(parent)
    if version == "0.7.1":
        from tools.contraptions080 import baseline
        return baseline(parent)
    return source(parent), SOURCE


def workshop_pc(build):
    from tools.workshop071 import SOURCE
    hashes, digest = workshop_pin(build)
    root = directory(directory(build, "artifacts"), WORKSHOP_PATCH)
    manifest = regular(root / "manifest.json").read_bytes()
    require(sha(manifest) == digest, "Workshop manifest drift")
    report = json.loads(manifest)
    expected = SOURCE
    if report.get("version") == "0.8.1":
        from tools.cell081 import source as released080
        _, expected = released080(directory(build, "artifacts"))
    elif report.get("version") == "0.8.0":
        from tools.contraptions080 import baseline, MODULE_SHA
        _, expected = baseline(directory(build, "artifacts"))
        require(report["module_sha256"] == MODULE_SHA, "wrong Contraptions archive")
    require(report["case"] == WORKSHOP_PATCH and report["source_sha256"] == expected, "wrong Workshop baseline")
    folder = directory(directory(root, "ck"), "Data")
    result = {}
    for name, expected in hashes.items():
        blob = regular(folder / name).read_bytes()
        require(sha(blob) == expected == report["sha256"]["ck/Data/" + name], "Workshop package drift")
        result[name] = blob
    return result


def validate(build, paths, runtime, profile):
    require(profile in PROFILES, "unknown profile")
    require(runtime == "full" or profile in ("clean", "base-066", "base-070", UNIFIED, CANDIDATE, PERKS), "DLC needs full")
    profiles = directory(build, "profiles")
    baseline = json.loads(regular(child(profiles, runtime + ".json")).read_text(encoding="utf-8-sig"))
    require(stock(paths["game"], runtime) == baseline, "master, executable or geometry drift")
    masters = [audit.BASE] + (list(audit.MODULES.values()) if runtime == "full" else [])
    folder = directory(directory(profiles, profile), runtime)
    hashes = json.loads(regular(child(folder, "ini.json")).read_text(encoding="utf-8-sig"))
    require(set(hashes) == {k for k, area in CONFIG.items() if area == "documents"}, "invalid INI manifest")
    sources = {}
    for name, expected in hashes.items():
        value = regular(child(folder, name)).read_bytes()
        require(sha(value) == expected, f"wrong INI: {name}")
        for line in phase54.pc_profile.decode(value)[2].splitlines():
            key, _, setting = line.partition("=")
            if key.strip().lower() == "slocalsavepath":
                require(setting.split(";", 1)[0].strip().lower() in ("saves", "saves/", "saves\\"),
                        "unexpected save path")
        sources[name] = managed_ini(value) if paths.get("managed") else value
    plugins = [k for k in PROFILES[profile] if k.endswith(".esp")]
    sources["plugins.txt"] = "".join(f"*{name}\r\n" for name in plugins).encode("ascii")
    sources["loadorder.txt"] = "".join(f"{name}\r\n" for name in masters + plugins).encode("ascii")
    if profile == CANDIDATE:
        sources.update(candidate_pc(build))
    if profile == PERKS:
        sources.update(perks_pc(build))
    if profile == H3:
        baseline, _ = workshop_baseline(build)
        sources.update({name: baseline[name] for name in BASE})
    if profile == WORKSHOP_PATCH:
        sources.update(workshop_pc(build))
    for name, expected in PROFILES[profile].items():
        if profile in (CANDIDATE, PERKS, WORKSHOP_PATCH, H3):
            print("Integrated PC SHA-256", name, sha(sources[name]))
            continue
        if profile == UNIFIED and name == phase54.ARCHIVE:
            sources[name] = unified_pc(build)
            print("Unified PC SHA-256", sha(sources[name]))
            continue
        if name == PROBE:
            sources[name] = glyph_probe(paths["data"] / audit.BASE)
            continue
        group = "base-066" if profile == "base-066" else "base-070" if name in BASE else "dlc"
        source = child(directory(directory(build, "artifacts"), group), name)
        blob = source.read_bytes()
        require(sha(blob) == expected, f"wrong artifact: {name}")
        sources[name] = blob
    # Observe this file in place. It is never an input to staging.
    sources[CONTENT] = None
    return sources


def current(path):
    return file_sha(regular(path)) if os.path.lexists(path) else None


def protected_files(paths):
    """Read-only inventory, including personal saves and Steam metadata."""
    if not paths.get("managed"):
        return {}
    result = {}
    for area in ("local", "documents"):
        root = paths[area]
        excluded = {k.lower() for k, v in CONFIG.items() if v == area}
        pending = [root]
        while pending:
            folder = pending.pop()
            for path in folder.iterdir():
                if folder == root and path.name.lower() in excluded:
                    continue
                if area == "documents" and path == save_dir(paths):
                    continue
                info = plain(path)
                if stat.S_ISDIR(info.st_mode):
                    require(not os.path.ismount(path), "mounted profile subtree")
                    pending.append(path)
                else:
                    key = area + "/" + path.relative_to(root).as_posix()
                    result[key] = file_sha(regular(path))
    return result


def expected_output(name, paths, profile):
    """Match the Steam headers and ordered, active entries from the selected profile."""
    if name not in (CONTENT, "plugins.txt"):
        return False
    data = regular(paths["local"] / name).read_bytes()
    lines = data.splitlines(keepends=True)
    header = "19dd25d9e058cfd61dbcc65212b3d56048f52a9a9ac737126fc5f260d686869f"
    if name == "plugins.txt":
        header = "e2a25ce02d89899869a01875fa378460253523dddf397f832a3679725d99aad0"
    if sha(b"".join(lines[:2])) != header:
        return False
    plugins = [k for k in PROFILES[profile] if k.endswith(".esp")]
    official = []
    if name == CONTENT and paths["game"].name == "full":
        official = list(audit.MODULES.values())
        catalog = child(paths["game"], "Fallout4.ccc")
        if not catalog.is_file():
            return False
        esls = catalog.read_text(encoding="ascii").splitlines()
        if len(esls) != 9 or set(esls) != {p.name for p in paths["data"].glob("*.esl")}:
            return False
        official.extend(esls)
    expected = "".join(f"*{name}\n" for name in official + plugins)
    return b"".join(lines[2:]) == expected.encode("ascii")


def snapshot(state, paths, runtime, profile, sources):
    pending = child(state, "pending.json")
    require(not pending.exists(), "pending transaction")
    files = targets(paths, profile)
    require(files.keys() == sources.keys(), "incomplete profile")
    backups = directory(state, uuid.uuid4().hex, True)
    previous = {}
    for name, path in files.items():
        previous[name] = current(path)
        if previous[name] is not None:
            require(name in CONFIG, f"occupied target: {name}")
            write(backups / name, path.read_bytes())
            require(current(backups / name) == previous[name], "backup mismatch")
    entry = dict(runtime=runtime, profile=profile, backup=backups.name, previous=previous,
                 protected=protected_files(paths),
                 staged={k: previous[k] if k == CONTENT else sha(v) for k, v in sources.items()})
    entry.update(version=3, managed=bool(paths.get("managed")),
                 roots={k: str(paths[k]) for k in ("data", "documents", "local")})
    # Seal a second inventory from the actual backup set, including absent entries.
    record = dict(entry, previous={k: current(backups / k) for k in files})
    require(record == entry, "backup inventory mismatch")
    encoded = json.dumps(record, sort_keys=True).encode()
    write(backups / "inventory.json", encoded)
    write(pending, encoded)
    return entry


def restore(build, state, runtime=None, managed=False, accept=None, completed=False, trace=None, unified_blob=None,
            candidate_sources=None):
    pending = child(state, "pending.json")
    if not pending.exists():
        return
    idle()
    encoded = regular(pending).read_bytes()
    entry = json.loads(encoded)
    require(isinstance(entry, dict) and entry.get("version") == 3 and entry.get("managed") is managed,
            "invalid journal version or managed mode mismatch")
    require(isinstance(entry.get("backup"), str) and re.fullmatch("[0-9a-f]{32}", entry["backup"]),
            "invalid transaction ID")
    backup = directory(state, entry["backup"])
    require(regular(child(backup, "inventory.json")).read_bytes() == encoded,
            "journal differs from backup inventory")
    require(not os.path.lexists(backup / "restored.json"), "already completed transaction")
    require(runtime in (None, entry["runtime"]), "pending runtime mismatch")
    paths = locations(build, entry["runtime"])
    if managed:
        managed_paths(paths)
    require(entry["roots"] == {k: str(paths[k]) for k in ("data", "documents", "local")},
            "transaction roots changed")
    profile = entry["profile"]
    if candidate_sources is None:
        if profile == PERKS:
            _, pinned, _ = perks_pin(build)
        if profile == WORKSHOP_PATCH:
            pinned, _ = workshop_pin(build)
    if profile == CANDIDATE and candidate_sources is None:
        candidate_sources = candidate_pc(build)
    require(profile in PROFILES, "bad journal")
    files = targets(paths, profile)
    previous, staged = entry["previous"], entry["staged"]
    require(files.keys() == previous.keys() == staged.keys(), "journal keys mismatch")
    observed = {k: current(p) for k, p in files.items()}
    changes = {}
    for name in files:
        require(current(child(backup, name)) == previous[name], "damaged backup or false absence")
        if name == CONTENT:
            require(staged[name] == previous[name], "invalid content snapshot")
            continue
        require(isinstance(staged[name], str) and re.fullmatch("[0-9a-f]{64}", staged[name]), "invalid digest")
    save_files(save_dir(paths))
    if profile == H3:
        _, baseline_hashes = workshop_baseline(build)
    for name, path in files.items():
        value = observed[name]
        if name not in CONFIG:
            expected = PROFILES[profile][name]
            if profile == H3:
                expected = baseline_hashes[name]
            if profile == CANDIDATE:
                expected = sha(candidate_sources[name])
            if profile in (PERKS, WORKSHOP_PATCH):
                expected = sha(candidate_sources[name]) if candidate_sources is not None else pinned[name]
            if profile == UNIFIED and name == phase54.ARCHIVE:
                expected = sha(unified_blob if unified_blob is not None else unified_pc(build))
            require(previous[name] is None and (name == PROBE or staged[name] == expected)
                    and value in (None, staged[name]), f"unknown changed payload: {name}")
        if value not in (previous[name], staged[name]):
            changes[name] = value
    protected = protected_files(paths)
    initial = entry["protected"]
    require(isinstance(initial, dict), "bad profile inventory")
    delta = {k: [initial.get(k), protected.get(k)] for k in initial.keys() | protected.keys()
             if initial.get(k) != protected.get(k)}
    if delta:
        write(backup / "profile-diff.json", json.dumps(delta, sort_keys=True).encode())
    unexpected = [k for k in delta if not re.fullmatch(r"documents/Logs/BNet/BNet\.[0-3]\.log", k)]
    if trace is not None:
        trace.update(changed=sorted(changes), protected_drift=len(unexpected),
                     setting_digests={k: {"previous": previous[k], "staged": staged[k], "observed": v}
                                      for k, v in changes.items()})
    automatic = completed and all(value is not None and expected_output(k, paths, profile)
                                  and current(files[k]) == value for k, value in changes.items())
    if changes and not automatic and (managed or CONTENT in changes):
        if trace is not None:
            trace["gate"] = "unexpected_settings" if completed else "unconfirmed_exit_or_launch"
        token = sha(encoded + json.dumps(changes, sort_keys=True).encode())
        require(accept == token, f"review changed settings {changes} before recover --accept-current {token}")
    for name, value in changes.items():
        if value is not None:
            evidence = child(backup, "after-" + name)
            if not evidence.exists():
                write(evidence, files[name].read_bytes())
            require(current(backup / ("after-" + name)) == value, "changed configuration backup failed")
        elif name == CONTENT:
            write(child(backup, "deleted-content.json"), json.dumps(changes).encode())
    if unexpected and trace is not None:
        trace["gate"] = "protected_drift"
    require(not unexpected, f"unexpected profile changes: {unexpected}")
    for name, path in files.items():
        require(current(path) == observed[name], "concurrent modification")
        if observed[name] == previous[name]:
            continue
        if previous[name] is None:
            path.unlink()
        else:
            write(path, (backup / name).read_bytes())
    require(all(current(p) == previous[n] for n, p in files.items()), "rollback verification failed")
    archive_saves(paths, backup)
    os.replace(pending, backup / "restored.json")
    if trace is not None:
        trace["rollback"] = "automatic"
    print("Restored", entry["runtime"], backup.name)


def game_pids():
    output = subprocess.check_output([str(Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"),
                                      "/FI", "IMAGENAME eq Fallout4.exe", "/FO", "CSV", "/NH"])
    rows = csv.reader(io.StringIO(output.decode("mbcs", "replace")))
    return {int(row[1]) for row in rows if row and row[0].lower() == "fallout4.exe"}


def live_child(pid, verified):
    """Only reuse a checked path while the original process handle is live."""
    if verified is not None:
        process, image = verified
        if pid == process.pid and process.poll() is None:
            return image
    return None


def game_images(verified=None):
    """Windows process snapshot with image paths, including a replacement Steam PID."""
    import ctypes
    from ctypes import wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (w.DWORD, w.BOOL, w.DWORD)
    kernel.OpenProcess.restype = w.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD))
    kernel.CloseHandle.argtypes = (w.HANDLE,)
    result = {}
    for pid in game_pids():
        known = live_child(pid, verified)
        if known is not None:
            result[pid] = known
            continue
        if verified is not None and pid == verified[0].pid:
            # poll() confirmed exit while tasklist was running. Recheck before
            # querying the image of a potentially reused process ID.
            if pid not in game_pids():
                continue
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle and ctypes.get_last_error() == 87:
            continue  # exited during enumeration
        if not handle:
            error = ctypes.WinError(ctypes.get_last_error())
            raise OSError(f"OpenProcess Fallout4.exe PID {pid}: {error}") from error
        try:
            buf = ctypes.create_unicode_buffer(32768)
            length = w.DWORD(len(buf))
            if not kernel.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(length)):
                error = ctypes.WinError(ctypes.get_last_error())
                raise OSError(f"QueryFullProcessImageNameW Fallout4.exe PID {pid}: {error}") from error
            result[pid] = Path(buf.value).resolve(strict=True)
        finally:
            kernel.CloseHandle(handle)
    return result


def utc():
    return datetime.now(timezone.utc).isoformat()


def observe_focus(trace, pid):
    """Sample foreground ownership only. No input or window titles."""
    if os.name != "nt":
        return
    import ctypes
    try:
        user = ctypes.WinDLL("user32")
        user.GetForegroundWindow.restype = ctypes.c_void_p
        hwnd = user.GetForegroundWindow()
        owner = ctypes.c_ulong()
        if hwnd:
            user.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(owner))
        active = owner.value == pid if owner.value else None
        events = trace.setdefault("focus_samples", [])
        if not events or events[-1]["active"] != active:
            events.append(dict(utc=utc(), active=active))
    except (AttributeError, OSError):
        trace["focus_unavailable"] = True


STEAM_APP_ID = "377160"


def launch(game, trace=None):
    if trace is None:
        trace = {}
    trace["launch_utc"] = utc()
    exe = game / "Fallout4.exe"
    # Windows treats environment keys case-insensitively. Never mutate the runner.
    env = {k: v for k, v in os.environ.items() if k.casefold() != "steamappid"}
    env["SteamAppId"] = STEAM_APP_ID
    trace["steam_app_id"] = STEAM_APP_ID
    process = subprocess.Popen([str(exe)], cwd=game, env=env)
    trace.update(pid=process.pid, verified_pids=[])
    seen = set()
    quiet = None
    while True:
        verified = (process, exe) if process.pid in seen else None
        images = game_images(verified)
        for pid, image in images.items():
            require(image == exe, "Steam launched a different executable, close it before recovery")
            if pid not in seen:
                print("Verified game PID", pid, image, flush=True)
                seen.add(pid)
                trace["verified_pids"] = sorted(seen)
        if process.pid in images:
            observe_focus(trace, process.pid)
        if images or process.poll() is None:
            quiet = None
        elif quiet is None:
            quiet = time.monotonic()
        elif time.monotonic() - quiet >= (5 if seen else 15):
            break
        time.sleep(1)
    trace.update(exit_utc=utc(), exit_code=process.returncode,
                 exit_hex=f"0x{process.returncode & 0xffffffff:08X}")
    print("Game exit", process.pid, process.returncode, flush=True)
    require(process.returncode == 0, f"game exit {process.returncode}")
    require(seen == {process.pid}, "unverified launch or Steam handoff, inspect session evidence")


def checkpoint(build, name, runtime, profile, sources, data):
    """Load one independently reviewed disposable save, never the personal Saves folder."""
    require(re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name) and profile != "glyph-test",
            "invalid checkpoint or probe")
    folder = directory(directory(directory(build, "profiles"), "checkpoints"), name)
    seeds = validate_seed(folder)
    require(len(seeds) == 1, "checkpoint requires exactly one save")
    filename = next(iter(seeds))
    require(filename.lower().endswith(".fos"), "checkpoint requires .fos")
    check_dependencies(folder, seeds, sources)
    meta = json.loads(regular(child(folder, "checkpoint.json")).read_text(encoding="utf-8-sig"))
    require(meta["runtime"] == runtime and meta["profile"] == profile and
            meta["sha256"] == seeds[filename] and meta["filename"] == filename,
            "checkpoint identity mismatch")
    esls = sorted(p.name.lower() for p in data.iterdir() if p.suffix.lower() == ".esl")
    require(isinstance(meta["esl"], list) and all(isinstance(k, str) for k in meta["esl"]) and
            sorted(k.lower() for k in meta["esl"]) == esls, "checkpoint ESL mismatch")
    return folder, seeds


def session(build, state, runtime, profile, dry=False, managed=False, resume=None):
    require(not child(state, "pending.json").exists(), "recover pending transaction first")
    paths = locations(build, runtime)
    if managed:
        managed_paths(paths)
    sources = validate(build, paths, runtime, profile)
    print("Verified", runtime, profile, list(sources))
    folder = directory(directory(directory(build, "profiles"), profile), runtime)
    if resume is not None:
        folder, seeds = checkpoint(build, resume, runtime, profile, sources, paths["data"])
        print("Verified checkpoint", resume, seeds)
    else:
        seeds = validate_seed(folder)
        require(profile != "glyph-test" or not seeds, "probe requires a disposable new session")
        check_dependencies(folder, seeds, sources)
    saves = save_dir(paths)
    require(not list(saves.iterdir()), "isolated Saves must start empty")
    for path in targets(paths, profile).values():
        current(path)
    if dry:
        return
    isolated(paths)
    idle()
    entry = snapshot(state, paths, runtime, profile, sources)
    trace = dict(transaction=entry["backup"], runtime=runtime, profile=profile, resume=resume, seeds=seeds,
                 started_utc=utc(), verified_exit=False, rollback="pending")
    completed = False
    try:
        for name, path in targets(paths, profile).items():
            require(current(path) == entry["previous"][name], "target changed")
            if name != CONTENT:
                write(path, sources[name])
            require(current(path) == entry["staged"][name], "stage verification failed")
        for name, expected in seeds.items():
            dest = child(saves, name)
            require(not dest.exists(), "occupied save destination")
            payload = regular(child(directory(folder, "seed"), name)).read_bytes()
            require(sha(payload) == expected, "seed changed before staging")
            write(dest, payload)
            require(current(dest) == expected, "seed mismatch")
        idle()
        game = paths["game"]
        isolated(paths)
        require(protected_files(paths) == entry["protected"], "profile changed before launch")
        require(all(current(p) == entry["staged"][n] for n, p in targets(paths, profile).items()),
                "staged profile changed")
        try:
            launch(game, trace)
        except Exception as exc:
            # A review gate in finally can otherwise hide the launch failure.
            print("Launch failed before rollback:", game / "Fallout4.exe", exc, file=sys.stderr, flush=True)
            raise
        completed = True
        trace["verified_exit"] = True
    except BaseException as exc:
        trace["session_error"] = type(exc).__name__
        raise
    finally:
        try:
            restore(build, state, runtime, managed, completed=completed, trace=trace,
                    candidate_sources=sources if profile in (CANDIDATE, PERKS, WORKSHOP_PATCH) else None,
                    unified_blob=sources[phase54.ARCHIVE] if profile == UNIFIED else None)
        except BaseException as exc:
            trace["rollback_error"] = type(exc).__name__
            raise
        finally:
            # Non-authoritative telemetry. Recovery never depends on this file.
            try:
                trace["finished_utc"] = utc()
                folder = directory(state, entry["backup"])
                with child(folder, "session.json").open("x", encoding="utf-8") as stream:
                    json.dump(trace, stream, sort_keys=True, indent=2)
            except (OSError, ValueError, TypeError) as exc:
                print("Session diagnostics unavailable:", exc, file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", type=Path, default=ROOT, help="original project root")
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("list", "status", "recover", "restore", "verify", "run", "inspect"):
        p = sub.add_parser(name)
        if name in ("run", "verify", "restore", "inspect"):
            p.add_argument("--runtime", choices=RUNTIMES, required=True)
        if name in ("run", "verify"):
            p.add_argument("--resume", help="single verified checkpoint ID under build/profiles/checkpoints")
            p.add_argument("--profile", choices=PROFILES, required=name == "run", default="clean")
        if name in ("run", "verify", "restore", "recover"):
            p.add_argument("--managed", action="store_true", help="opt in to backed-up Windows profile files")
        if name == "recover":
            p.add_argument("--accept-current", help="reviewed transaction-specific settings change digest")
        if name == "run":
            p.add_argument("--sync-paused", action="store_true", help="confirm Steam Cloud and OneDrive are paused")
            p.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "list":
            print(json.dumps(PROFILES, indent=2))
            return
        build = directory(args.root.resolve(strict=True), "build")
        state = directory(build, "profile-state", True)
        with lock(state):
            if args.action == "inspect":
                game = directory(directory(build, "runtime"), args.runtime)
                print(json.dumps(stock(game, args.runtime), indent=2))
            elif args.action == "status":
                path = child(state, "pending.json")
                print(regular(path).read_text() if path.exists() else "No pending transaction")
            elif args.action in ("restore", "recover"):
                restore(build, state, getattr(args, "runtime", None), args.managed,
                        getattr(args, "accept_current", None))
            else:
                dry = args.action == "verify" or args.dry_run
                require(dry or not args.managed or args.sync_paused, "managed launch requires --sync-paused")
                session(build, state, args.runtime, args.profile, dry, args.managed, args.resume)
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Profile stopped: {exc}\n")


if __name__ == "__main__":
    main()
