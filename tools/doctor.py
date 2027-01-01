"""Read-only Windows workspace preflight. Never repair ACLs or launch Fallout."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools import run_profile as rp


def owners(root, expected):
    if not expected or not re.fullmatch(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+", expected):
        raise ValueError("supply trusted --owner-sid or F4UA_OWNER_SID from the regular Windows account")
    if os.name != "nt":
        raise ValueError("Windows ownership unverified")
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    script = """$ErrorActionPreference='Stop'
foreach ($p in @('.', '.git')) {
    $acl = Get-Acl -LiteralPath $p
    $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
}"""
    result = subprocess.check_output([str(shell), "-NoProfile", "-NonInteractive", "-Command", script],
                                     cwd=root, timeout=30).decode("ascii").splitlines()
    if result != [expected, expected]:
        raise ValueError(f"owner mismatch (root, .git): {result}")
    return "root + .git match trusted SID"


def git_state(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
                                        "-C", str(root), *args], timeout=90).decode("utf-8")
    if Path(git("rev-parse", "--show-toplevel").rstrip()) != root:
        raise ValueError("unexpected Git root")
    status = git("status", "--porcelain=v1", "-b", "-unormal")
    trees = [Path(field[9:]) for field in git("worktree", "list", "--porcelain", "-z").split("\0")
             if field.startswith("worktree ")]
    if not trees or trees[0] != root:
        raise ValueError("run from the original checkout")
    print(status.rstrip(), git("rev-parse", "HEAD").strip())
    return trees


def inventory(roots):
    games, data, errors = set(), set(), []
    skipped = 0
    for root in sorted(set(roots), key=lambda p: len(p.parts)):
        try:
            if not stat.S_ISDIR(rp.plain(root).st_mode):
                raise ValueError("invalid worktree")
        except (ValueError, OSError) as exc:
            errors.append(str(exc))
            continue
        stack = [root]
        while stack:
            folder = stack.pop()
            try:
                for p in folder.iterdir():
                    try:
                        info = p.lstat()
                        if (stat.S_ISLNK(info.st_mode) or
                                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                            skipped += 1
                            if p.name.lower() in ("fallout4.exe", "data", "fallout4.esm"):
                                errors.append(f"linked game entry: {p}")
                        elif stat.S_ISDIR(info.st_mode):
                            if p in roots:
                                continue
                            if os.path.ismount(p):
                                skipped += 1
                                continue
                            stack.append(p)
                        elif stat.S_ISREG(info.st_mode):
                            if p.name.lower() == "fallout4.exe":
                                games.add(folder)
                            if folder.name.lower() == "data" and p.name.lower() == "fallout4.esm":
                                data.add(folder.parent)
                    except OSError as exc:
                        errors.append(str(exc))
            except OSError as exc:
                errors.append(str(exc))
    return games, data, skipped, errors


def pending(root):
    folder = root
    for name in ("build", "profile-state", "pending.json"):
        folder = rp.child(folder, name)
        if not folder.exists():
            return "none"
    raise ValueError(f"pending transaction: {folder}")


def resources(root, runtime):
    build = rp.directory(root, "build")
    game = rp.directory(rp.directory(build, "runtime"), runtime)
    profiles = rp.directory(build, "profiles")
    baseline = rp.regular(rp.child(profiles, runtime + ".json"))
    actual = rp.stock(game, runtime)
    esls = sum(name.endswith(".esl") for name in actual["geometry"])
    if actual != json.loads(baseline.read_text(encoding="utf-8-sig")) or esls != (9 if runtime == "full" else 0):
        raise ValueError("stock inventory mismatch")
    return f"stock matches baseline, ESL={esls}"


def reviewed_assets(root, games, data):
    """Only exact, reviewed partial markers. Never exempt a paired installation."""
    manifest = root / "build/profiles/resource-only.json"
    if not os.path.lexists(manifest):
        return set()
    folder = rp.directory(rp.directory(root, "build"), "profiles")
    items = json.loads(rp.regular(rp.child(folder, manifest.name)).read_text(encoding="utf-8-sig"))
    rp.require(isinstance(items, dict), "expected resource marker map")
    missing = dict(items)
    found = set()
    for path in games ^ data:
        if not path.is_relative_to(root / "build") or path.is_relative_to(root / "build/runtime"):
            continue
        marker = path / ("Fallout4.exe" if path in games else "Data/Fallout4.esm")
        key = marker.relative_to(root).as_posix()
        if key not in items:
            from tools.build_root import original_key
            old = original_key(key)
            if old == key or old not in items or os.path.lexists(root / old):
                continue
            key = old
        rp.require(stat.S_ISREG(rp.plain(marker).st_mode) and rp.file_sha(marker) == items[key],
                   f"changed resource marker: {key}")
        # A Data set containing game archives still needs investigation.
        payload = rp.child(path, "Data")
        if payload.is_dir() and any(p.suffix.lower() == ".ba2" for p in payload.iterdir()):
            raise ValueError(f"review Data archives separately: {key}")
        found.add(path)
        missing.pop(key)
    if missing and (root / "build/evidence/migration").is_dir():
        from tools.retire_worktree import archived_markers
        archived_markers(root, missing)
    rp.require(not missing, "unknown, paired or stale resource marker")
    return found


def diagnose(root, sid, minimum):
    failed = []
    def check(label, callback):
        try:
            value = callback()
            print("OK", label, value)
            return value
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
            failed.append(label)
            print("FAIL", label, exc)
    def owner_check():
        rp.plain(root)
        rp.directory(root, ".git")
        return owners(root, sid)
    check("OWNER", owner_check)
    roots = check("GIT", lambda: git_state(root))
    check("PENDING", lambda: pending(root))
    free = check("FREE_BYTES", lambda: shutil.disk_usage(root).free)
    if free is not None and free < minimum * 1024**3:
        print("FAIL insufficient free space")
        failed.append("SPACE")
    stock = [check(name, lambda: resources(root, name)) for name in rp.RUNTIMES]
    games, data, skipped, errors = inventory(roots or [root])
    print("EXE", len(games), "DATA_WITH_MASTER", len(data), "PAIRS", len(games & data), "SKIPPED", skipped)
    assets = check("REVIEWED_ASSETS", lambda: reviewed_assets(root, games, data)) or set()
    for path in sorted(games | data):
        print("PAIR" if path in games & data else "RESOURCE" if path in assets else "PARTIAL", path)
    for error in errors:
        print("FAIL inventory", error)
    canonical = {root / "build/runtime" / n for n in rp.RUNTIMES}
    if not roots or errors or not all(stock) or not canonical.issubset(games & data):
        failed.append("INVENTORY")
    extras = (games | data) - canonical - assets
    print("STATIC_LAYOUT =", "UNVERIFIED" if "INVENTORY" in failed else
          "EXTRA" if extras else "TWO_CANDIDATES")
    print("Runtime, sandbox and rollback require separate verification.")
    return 2 if failed else int(bool(extras))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-sid", default=os.environ.get("F4UA_OWNER_SID"))
    parser.add_argument("--min-free-gib", type=int, default=0)
    args = parser.parse_args()
    if args.min_free_gib < 0:
        parser.error("negative free space threshold")
    sys.exit(diagnose(ROOT, args.owner_sid, args.min_free_gib))
