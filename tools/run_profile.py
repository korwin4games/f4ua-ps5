"""Run one pinned Fallout 4 profile in an isolated Steam test environment."""
import argparse
from contextlib import contextmanager
import csv
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import uuid

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import phase42, phase4321, phase54, phase4_audit as audit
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
CONFIG = {"plugins.txt": "local", "loadorder.txt": "local", "Fallout4.ini": "documents",
          "Fallout4Prefs.ini": "documents", "Fallout4Custom.ini": "documents"}
ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def child(parent, name):
    path = parent / name
    if os.path.lexists(path):
        info = plain(path)
        require(not stat.S_ISDIR(info.st_mode) or not path.is_mount(), f"mounted directory: {path}")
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


def isolated(paths):
    """Never create redirects or write into personal known folders."""
    require(os.name == "nt", "actual game sessions require Windows")
    import ctypes
    for key, csidl, suffix in (("local", 28, "Fallout4"), ("documents", 5, "My Games/Fallout4")):
        buf = ctypes.create_unicode_buffer(32768)
        require(not ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf), "known folder lookup")
        actual = (Path(buf.value) / suffix).resolve(strict=True)
        require(actual == paths[key], f"Windows {key} must already resolve to {paths[key]}")
    saves = child(paths["documents"], "Saves")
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
                require(not path.is_mount(), "mounted Data subtree")
                pending.append(path)
            elif path.suffix.lower() in (".csg", ".cdx", ".esl"):
                geometry[path.relative_to(data).as_posix().lower()] = file_sha(path)
    require(all(any(k.endswith(ext) for k in geometry) for ext in (".csg", ".cdx")), "missing geometry")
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
    saves = directory(paths["documents"], "Saves")
    destination = directory(backup, "saves", True)
    for name, digest in save_files(saves).items():
        target = child(destination, name)
        require(not target.exists(), "save archive collision")
        os.rename(saves / name, target)
        require(current(target) == digest, "save archive mismatch")


def validate(build, paths, runtime, profile):
    require(profile in PROFILES, "unknown profile")
    require(runtime == "full" or profile in ("clean", "base-066", "base-070"), "DLC needs full")
    profiles = directory(build, "profiles")
    baseline = json.loads(regular(child(profiles, runtime + ".json")).read_text(encoding="utf-8-sig"))
    require(stock(paths["game"], runtime) == baseline, "master, executable or geometry drift")
    masters = [audit.BASE] + (list(audit.MODULES.values()) if runtime == "full" else [])
    folder = directory(directory(profiles, profile), runtime)
    hashes = json.loads(regular(child(folder, "ini.json")).read_text(encoding="utf-8-sig"))
    require(set(hashes) == set(CONFIG) - {"plugins.txt", "loadorder.txt"}, "invalid INI manifest")
    sources = {}
    for name, expected in hashes.items():
        value = regular(child(folder, name)).read_bytes()
        require(sha(value) == expected, f"wrong INI: {name}")
        for line in phase54.pc_profile.decode(value)[2].splitlines():
            key, _, setting = line.partition("=")
            if key.strip().lower() == "slocalsavepath":
                require(setting.split(";", 1)[0].strip().lower() in ("saves", "saves/", "saves\\"),
                        "unexpected save path")
        sources[name] = value
    plugins = [k for k in PROFILES[profile] if k.endswith(".esp")]
    sources["plugins.txt"] = "".join(f"*{name}\r\n" for name in plugins).encode("ascii")
    sources["loadorder.txt"] = "".join(f"{name}\r\n" for name in masters + plugins).encode("ascii")
    for name, expected in PROFILES[profile].items():
        group = "base-066" if profile == "base-066" else "base-070" if name in BASE else "dlc"
        source = child(directory(directory(build, "artifacts"), group), name)
        blob = source.read_bytes()
        require(sha(blob) == expected, f"wrong artifact: {name}")
        sources[name] = blob
    return sources


def current(path):
    return file_sha(regular(path)) if os.path.lexists(path) else None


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
                 staged={k: sha(v) for k, v in sources.items()})
    write(pending, json.dumps(entry).encode())
    return entry


def restore(build, state, runtime=None):
    pending = child(state, "pending.json")
    if not pending.exists():
        return
    idle()
    entry = json.loads(regular(pending).read_bytes())
    require(runtime in (None, entry["runtime"]), "pending runtime mismatch")
    paths = locations(build, entry["runtime"])
    profile = entry["profile"]
    require(profile in PROFILES and uuid.UUID(entry["backup"]).hex == entry["backup"], "bad journal")
    backup = directory(state, entry["backup"])
    files = targets(paths, profile)
    previous, staged = entry["previous"], entry["staged"]
    require(files.keys() == previous.keys() == staged.keys(), "journal keys mismatch")
    for name, path in files.items():
        value = current(path)
        if name not in CONFIG:
            require(previous[name] is None and staged[name] == PROFILES[profile][name]
                    and value in (None, staged[name]), f"unknown changed payload: {name}")
        elif previous[name] is not None:
            require(current(child(backup, name)) == previous[name], "damaged backup")
        if value not in (None, previous[name], staged[name]):
            write(backup / ("after-" + name), path.read_bytes())
    for name, path in files.items():
        if current(path) == previous[name]:
            continue
        if previous[name] is None:
            path.unlink()
        else:
            write(path, (backup / name).read_bytes())
    require(all(current(p) == previous[n] for n, p in files.items()), "rollback verification failed")
    archive_saves(paths, backup)
    os.replace(pending, backup / "restored.json")
    print("Restored", entry["runtime"], backup.name)


def launch(game):
    # Start the isolated executable directly. A short-lived Steam handoff is not a valid session.
    started = time.monotonic()
    process = subprocess.Popen([str(game / "Fallout4.exe")], cwd=game)
    print("Game PID", process.pid, flush=True)
    code = process.wait()
    require(code == 0, f"game exit {code}")
    if time.monotonic() - started < 5:
        time.sleep(5)
        raise ValueError("short launch, verify Steam process and profile")


def session(build, state, runtime, profile, dry=False):
    require(not child(state, "pending.json").exists(), "recover pending transaction first")
    paths = locations(build, runtime)
    sources = validate(build, paths, runtime, profile)
    print("Verified", runtime, profile, list(sources))
    folder = directory(directory(directory(build, "profiles"), profile), runtime)
    seeds = validate_seed(folder)
    saves = directory(paths["documents"], "Saves")
    require(not list(saves.iterdir()), "isolated Saves must start empty")
    for path in targets(paths, profile).values():
        current(path)
    if dry:
        return
    isolated(paths)
    idle()
    entry = snapshot(state, paths, runtime, profile, sources)
    try:
        for name, path in targets(paths, profile).items():
            require(current(path) == entry["previous"][name], "target changed")
            write(path, sources[name])
            require(current(path) == entry["staged"][name], "stage verification failed")
        for name, expected in seeds.items():
            dest = child(saves, name)
            require(not dest.exists(), "occupied save destination")
            write(dest, regular(folder / "seed" / name).read_bytes())
            require(current(dest) == expected, "seed mismatch")
        idle()
        game = paths["game"]
        isolated(paths)
        launch(game)
    finally:
        restore(build, state, runtime)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", type=Path, default=ROOT, help="original project root")
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("list", "status", "recover", "restore", "verify", "run", "inspect"):
        p = sub.add_parser(name)
        if name in ("run", "verify", "restore", "inspect"):
            p.add_argument("--runtime", choices=RUNTIMES, required=True)
        if name in ("run", "verify"):
            p.add_argument("--profile", choices=PROFILES, required=name == "run", default="clean")
        if name == "run":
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
                restore(build, state, getattr(args, "runtime", None))
            else:
                session(build, state, args.runtime, args.profile, args.action == "verify" or args.dry_run)
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Profile stopped: {exc}\n")


if __name__ == "__main__":
    main()
