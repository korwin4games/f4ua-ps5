"""Migrate verified build inputs, then consolidate one explicitly retired tree per plan."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import re
import shutil
import stat
import tempfile

from tools import cleanup, current_package, package070, phase53, run_profile as rp, phase54 as pkg
from tools.phase12_inputs import file_sha, sha
from tools.run_profile import child, directory, regular, require

PROTECTED = {"runtime", "artifacts", "profiles", "profile-state", "current", "evidence",
             "backups", "ck-backups", "saves", "local", "inputs", "worktrees", "archive"}
BASELINE_SHA256 = {
    pkg.PLUGIN: "2b9bc54870c58c1471e215670460f26ce09bd4659fb5480c226275c6689d8143",
    pkg.ARCHIVE: "adbcf2ac7d0e2cb739ce2e3be66a4c36e3e57e5e51137c07515b1d5fdcb1f174",
    pkg.PLAYSTATION_ARCHIVE: "5d821f7e8bde42689efdb1195c983d251b70e39c05419336dcefdf45e7c632e6",
    pkg.XBOX_ARCHIVE: "ebc21fa85b5796be6c7eb24bcccf18336bd82d52aca804eaf13b48eafe0de5f9",
}
PC_ZIP = "9332212c2a849557c100c89f131852d0d20bda382b6b446caf769272905cdcf6"


def encode(obj):
    return (json.dumps(obj, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode()


def checked(root, key):
    folder = root
    for part in Path(key).parts:
        folder = directory(folder, part)
    return folder


def inspect(root, folder):
    """No glob deletion, symlinks, junctions, linked files, game trees or Git metadata."""
    cleanup.untracked(root, folder)
    # A registered worktree remains protected even if its .git file is missing.
    worktrees = subprocess.check_output(["git", "-C", str(root), "worktree", "list", "--porcelain", "-z"])
    for line in worktrees.split(b"\0"):
        if line.startswith(b"worktree "):
            tree = Path(os.fsdecode(line[9:])).resolve()
            require(not tree.is_relative_to(folder) and (tree == root or not folder.is_relative_to(tree)),
                    f"registered worktree: {tree}")
    files, dirs = {}, []
    build = root / "build"

    def visit(path):
        name = path.name.lower()
        require("backup" not in name and name not in {".git", "fallout4.exe", "creationkit.exe", "fallout4.esm", "pending.json"}
                and path.suffix.lower() != ".fos", f"protected path: {path}")
        info = cleanup.plain(path)
        key = path.relative_to(build).as_posix()
        if stat.S_ISDIR(info.st_mode):
            require(not os.path.ismount(path), f"mount: {path}")
            for item in sorted(path.iterdir()):
                visit(item)
            dirs.append(key)
        else:
            files[key] = dict(size=info.st_size, sha256=file_sha(regular(path)))

    visit(folder)
    return files, dirs


def baseline(folder):
    data = checked(folder, "ck/Data")
    require({p.name for p in data.iterdir()} == BASELINE_SHA256.keys(), "wrong baseline files")
    for name, digest in BASELINE_SHA256.items():
        require(file_sha(regular(data / name)) == digest, f"baseline mismatch: {name}")
    require(file_sha(regular(directory(folder, "pc") / Path(package070.ZIP).name)) == PC_ZIP,
            "wrong 0.7.0 ZIP")
    manifest = regular(folder / "manifest.json").read_bytes()
    expected = {"ck/Data/" + k: v for k, v in BASELINE_SHA256.items()}
    expected[package070.ZIP] = PC_ZIP
    require(json.loads(manifest)["sha256"] == expected, "baseline manifest mismatch")
    expected["manifest.json"] = sha(manifest)
    require(regular(folder / "SHA256SUMS").read_bytes() ==
            "".join(f"{v}  {k}\n" for k, v in sorted(expected.items())).encode(), "wrong baseline sums")


def moves(root):
    build = root / "build"
    if child(build, "phase4").exists():
        directory(build, "phase4")
    artifacts = directory(build, "artifacts")
    result = []
    pairs = [(f"phase4/{package070.LABEL}", "artifacts/baseline"),
             ("phase52-fonts", "artifacts/inputs/fonts")]
    inputs = child(artifacts, "inputs")
    if not (inputs / "base-template").exists():
        for legacy in ("phase511", "phase511-reviewed"):
            old = child(build, legacy)
            if old.is_dir() and child(old, phase53.MODE_A).is_dir() and child(old / phase53.MODE_A, phase53.PLUGIN).is_file():
                pairs.append((legacy, "artifacts/inputs/base-template"))
                break
    if child(directory(build, "profiles"), rp.PERKS).exists():
        pin = directory(build / "profiles", rp.PERKS)
        if child(pin, "package.json").exists():
            run, _, _ = rp.perks_pin(build)
            pairs.append(("phase4/perks070-" + run, "artifacts/inputs/perk-control"))
    for before, after in pairs:
        src, dst = build / before, build / after
        if dst.exists():
            checked(build, after)
            if after == "artifacts/baseline":
                baseline(dst)
            require(not src.exists(), f"both paths exist: {src} and {dst}")
            continue
        if not src.exists() and before == "phase52-fonts":
            continue
        checked(build, before)
        if after == "artifacts/baseline":
            baseline(src)
        if before == "phase52-fonts":
            regular(src / "OFL.txt")
        files, dirs = inspect(root, src)
        if after.endswith("perk-control"):
            rp.perks_pc(build)
        if after.endswith("base-template"):
            phase53.inputs(src)
        result.append(dict(source=before, target=after, files=files, dirs=dirs))
    return result


def retired(root, name):
    build = root / "build"
    parts = name.split("/")
    require(len(parts) == 1 or (len(parts) == 2 and parts[0] == "phase4"), "select a direct build or phase4 child")
    require(parts[0].lower() not in PROTECTED and all(re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_. -]*", p)
            and not p.endswith((" ", ".")) for p in parts), "protected or invalid retirement target")
    folder = build
    for part in parts:
        require(part in {p.name for p in folder.iterdir()}, "use exact existing name")
        folder = child(folder, part)
    files, dirs = inspect(root, folder)
    return dict(source=name, files=files, dirs=dirs)


def plan(root, name):
    build = directory(root, "build")
    directory(root, ".git")
    require(Path(subprocess.check_output(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                                        text=True).strip()).resolve() == root, "use original project root")
    state = directory(build, "profile-state")
    require(not child(state, "pending.json").exists(), "pending transaction")
    current, _ = current_package.read_current(directory(build, "current"))
    require(current["sha256"] == BASELINE_SHA256, "expected verified 0.7.0 current before migration")
    pending = moves(root)
    require(not name or not pending, "migrate active inputs first")
    return dict(root=str(root), moves=pending, retire=retired(root, name) if name else None)


def unpacked_digest(path):
    result = hashlib.sha256()
    try:
        with gzip.open(regular(path), "rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                result.update(chunk)
    except (OSError, EOFError) as exc:
        raise ValueError(f"invalid archive object: {path}") from exc
    return result.hexdigest()


def preserve(src, dest, digest, reader=regular):
    if not os.path.lexists(dest):
        require(shutil.disk_usage(dest.parent).free > reader(src).stat().st_size * 1.01 + 64 * 1024**2,
                "insufficient space for verified archive, retire smaller groups first")
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            staged = Path(tmp) / "object"
            with reader(src).open("rb") as stream, staged.open("xb") as output:
                with gzip.GzipFile(filename="", mode="wb", fileobj=output, compresslevel=1, mtime=0) as zipped:
                    shutil.copyfileobj(stream, zipped, 1024 * 1024)
                output.flush()
                os.fsync(output.fileno())
            require(unpacked_digest(staged) == digest, f"archive write mismatch: {src}")
            require(not os.path.lexists(dest), "concurrent object writer")
            staged.rename(dest)
    require(unpacked_digest(dest) == digest, f"invalid archive object: {dest}")


def apply(root, proposal, token):
    build = root / "build"
    evidence = directory(build, "evidence", True)
    journal = directory(directory(evidence, "migration", True), token, True)
    plan_path = child(journal, "plan.json")
    if not plan_path.exists():
        rp.write(plan_path, encode(proposal))
    require(sha(regular(plan_path).read_bytes()) == token, "wrong migration journal")
    mapping = {}
    for move in proposal["moves"]:
        src = checked(build, move["source"])
        dst = build / move["target"]
        directory(build / "artifacts", "inputs", True)
        require(not os.path.lexists(dst), f"target exists: {dst}")
        require(inspect(root, src) == (move["files"], move["dirs"]), "changed input")
        src.rename(dst)
        for key, entry in move["files"].items():
            target = dst / (build / key).relative_to(src)
            require(file_sha(regular(target)) == entry["sha256"], f"move mismatch: {target}")
            mapping[key] = target.relative_to(build).as_posix()
    item = proposal["retire"]
    if item:
        legacy = directory(build / "artifacts", "legacy", True)
        objects = directory(legacy, "objects", True)
        for key, entry in item["files"].items():
            digest = entry["sha256"]
            target = directory(objects, digest[:2], True) / (digest + ".gz")
            preserve(build / key, target, digest)
            mapping[key] = target.relative_to(build).as_posix()
    path = child(journal, "legacy-paths.json")
    rp.write(path, encode(mapping))
    require(json.loads(regular(path).read_bytes()) == mapping, "path map mismatch")
    if item:
        require(retired(root, item["source"]) == item, "retired tree changed")
        rp.idle()
        for key, entry in item["files"].items():
            src = checked(build, Path(key).parent) / Path(key).name
            target = checked(build, Path(mapping[key]).parent) / Path(mapping[key]).name
            require(file_sha(regular(src)) == entry["sha256"] == unpacked_digest(target),
                    f"changed before removal: {key}")
            src.unlink()
        for key in item["dirs"]:
            checked(build, key).rmdir()
    rp.write(child(journal, "complete.json"), encode(dict(plan=token, verified=len(mapping))))
    print("Verified map:", path)


def run(root, name, approved):
    root = root.resolve(strict=True)
    proposal = plan(root, name)
    token = sha(encode(proposal))
    if not name and not proposal["moves"]:
        print("Stable baseline verified, no input moves needed.")
        return
    for entry in proposal["moves"] or [proposal["retire"]]:
        print(entry["source"], "->", entry.get("target", "artifacts/legacy/objects"),
              len(entry["files"]), "files,", sum(v["size"] for v in entry["files"].values()), "logical bytes")
    print("PLAN_SHA256", token)
    if approved is None:
        return
    require(approved == token, "stale plan or wrong digest")
    before = shutil.disk_usage(root).free
    with rp.lock(directory(root / "build", "profile-state")):
        rp.idle()
        require(plan(root, name) == proposal, "changed plan")
        apply(root, proposal, token)
    print("Volume free space change:", shutil.disk_usage(root).free - before)
