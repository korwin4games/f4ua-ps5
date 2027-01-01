"""Consolidate the historical build root by rename only. Never traverse a junction."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

from tools import cleanup, run_profile as rp
from tools.run_profile import child, directory, require

ROOTS = {"artifacts", "backups", "ck-backups", "current", "evidence", "profiles",
         "profile-state", "runtime", "authoring", "tools", "temporary"}
HISTORY = {
    "phase4": "workshop", "phase51": "base", "phase511": "base-review",
    "phase52": "interface", "phase53": "integration", "phase54": "platforms",
    "phase542-evidence": "rendering", "phase543": "documents",
    "phase543-pipboy": "pipboy", "stock-mq101": "intro",
    "pc-run-m4g0nj_5": "steam", "disk-check-20261229": "storage",
}
TREES = ("phase423-a06fc6b", "phase423-d07e928", "phase43-6c3865f",
         "phase432-3f50e89", "phase432-e3dc3c0", "phase4321-3c5b45e",
         "pm173", "pm7bbc", "qa725", "rc070-ae8b535")
DEST = {key: "evidence/history/" + value for key, value in HISTORY.items()}
DEST.update({name: "artifacts/trees/" + name.split("-")[-1] for name in TREES})
JUNCTION = "phase54-backups"
DEST.update({"checkout-cleanup": "backups/checkouts", JUNCTION: "backups/external"})


def original_key(key):
    for old, dest in DEST.items():
        prefix = "build/" + dest + "/"
        if key.startswith(prefix):
            return "build/" + old + "/" + key[len(prefix):]
    return key


def git(path, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
                                    "-C", str(path), *args]).decode("utf-8")


def worktrees(root):
    paths = [Path(line[9:]) for line in git(root, "worktree", "list", "--porcelain", "-z").split("\0")
             if line.startswith("worktree ")]
    require(paths and paths[0] == root, "original checkout required")
    return paths[1:]


def junction(path):
    info = path.lstat()
    require(os.name == "nt" and getattr(info, "st_reparse_tag", 0) == stat.IO_REPARSE_TAG_MOUNT_POINT,
            "expected Windows junction")
    target = os.readlink(path)
    require(target.startswith("\\\\?\\") and target[4:7].endswith(":\\") and target[4].isalpha(),
            "expected absolute drive junction")
    return target


def fingerprint(path):
    # A rename preserves ignored files, NTFS identities and hardlinks. Do not follow links.
    hashes = hashlib.sha256()
    stack = [path]
    while stack:
        item = stack.pop()
        info = item.lstat()
        key = item.relative_to(path).as_posix()
        linked = stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        if linked:
            value = ["link", os.readlink(item)]
        elif stat.S_ISDIR(info.st_mode):
            require(not os.path.ismount(item), f"mounted directory: {item}")
            stack.extend(sorted(item.iterdir(), key=lambda p: p.name))
            value = ["dir"]
        else:
            require(stat.S_ISREG(info.st_mode), f"special entry: {item}")
            require(item.name.lower() != ".git", "nested Git metadata")
            value = ["file", info.st_size, rp.file_sha(item)]
        hashes.update(json.dumps([key, value]).encode() + b"\n")
    return hashes.hexdigest()


def destination(build, name, create=False):
    folder = build
    for part in Path(DEST[name]).parent.parts:
        if create or os.path.lexists(folder / part):
            folder = directory(folder, part, create)
        else:
            folder = folder / part
    return folder / Path(DEST[name]).name


def plan(root, only=None):
    require(only is None or only in DEST, "unknown historical directory")
    directory(root, ".git")
    build = directory(root, "build")
    state = directory(build, "profile-state")
    require(not child(state, "pending.json").exists(), "pending transaction")
    directory(directory(build, "artifacts"), "baseline")
    trees = worktrees(root)
    if not only:
        require(not trees, f"retire historical worktrees first: {trees}")
        old = child(directory(build, "artifacts"), "trees")
        require(not old.exists(), "leftover artifacts/trees")
    entries = []
    for src in sorted(build.iterdir()):
        name = src.name
        if only and name != only:
            continue
        if name in ROOTS:
            directory(build, name)
            continue
        if name not in DEST and stat.S_ISREG(src.lstat().st_mode):
            print("Unchanged root file:", name)
            continue
        require(name in DEST, f"unclassified build entry: {name}")
        dst = destination(build, name)
        require(not os.path.lexists(dst) and dst not in trees, f"occupied destination: {dst}")
        require(not any(t != src and t.is_relative_to(src) for t in trees), f"nested worktree: {src}")
        cleanup.untracked(root, src)
        require(name not in TREES and src not in trees, f"retire separately: {src}")
        if name == JUNCTION:
            proof = junction(src)
        else:
            directory(build, name)
            proof = fingerprint(src)
        entries.append(dict(source=name, target=DEST[name], proof=proof))
    return dict(root=str(root), only=only, entries=entries)


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()


def run(root, approved, only=None):
    root = root.resolve(strict=True)
    proposal = plan(root, only)
    token = hashlib.sha256(encode(proposal)).hexdigest()
    for row in proposal["entries"]:
        print(row["source"], "->", row["target"])
    if not proposal["entries"]:
        print(f"Selected path cleared: {only}" if only else "BUILD_ROOT_CLEAN = PASS")
        return
    print("PLAN_SHA256", token)
    if approved is None:
        return
    require(approved == token, "stale root plan")
    build = root / "build"
    with rp.lock(directory(build, "profile-state")):
        rp.idle()
        require(plan(root, only) == proposal, "changed root plan")
        evidence = directory(build, "evidence", True)
        journal = directory(directory(evidence, "migration", True), token, True)
        rp.write(child(journal, "root-plan.json"), encode(proposal))
        for row in proposal["entries"]:
            name = row["source"]
            src = build / name
            dst = destination(build, name, True)
            require(not os.path.lexists(dst), f"occupied destination: {dst}")
            if name == JUNCTION:
                require(junction(src) == row["proof"], "changed junction")
            else:
                directory(build, name)
            src.rename(dst)
            proof = junction(dst) if name == JUNCTION else fingerprint(dst)
            require(proof == row["proof"] and not os.path.lexists(src), f"verify moved data: {dst}")
            rp.write(child(journal, name + ".json"), encode(row))
        require(not plan(root, only)["entries"], "unexpected build entry")
        rp.write(child(journal, "complete.json"), encode(dict(plan=token)))
        print(f"Selected path cleared: {only}" if only else "BUILD_ROOT_CLEAN = PASS")
