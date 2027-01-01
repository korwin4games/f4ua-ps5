"""Inventory build/ and remove only explicitly released, verified Phase 4 duplicates."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
RUN = re.compile(r"(pilot|continuation|workshop0[23]|safe-base|workshop)-[A-Za-z0-9_-]+")
PRODUCT = re.compile(r"F4UA[A-Za-z0-9_]+(?:\.esp| - Main\.ba2)")
MARK = ".cleanup-passed"


def plain(path):
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode))):
        raise ValueError(f"link or special file: {path}")
    return info


def inventory(build):
    """Logical bytes, not a claim about allocation or free space."""
    for item in sorted(build.iterdir()):
        total = linked = skipped = 0
        pending = [item]
        while pending:
            path = pending.pop()
            try:
                info = plain(path)
                if stat.S_ISDIR(info.st_mode):
                    if path.name == ".git" or os.path.ismount(path):
                        skipped += 1
                    else:
                        pending.extend(path.iterdir())
                else:
                    total += info.st_size
                    if info.st_nlink > 1:
                        linked += info.st_size
            except (OSError, ValueError):
                skipped += 1
        print(f"{item.name}: {total:,} logical bytes, {linked:,} hardlinked, {skipped} skipped")


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def inspect(run):
    for directory in (run.parent.parent, run.parent, run):
        if not stat.S_ISDIR(plain(directory).st_mode) or os.path.ismount(directory):
            raise ValueError("unexpected directory or mount")
    entries = {}
    for path in run.iterdir():
        info = plain(path)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("nested directory or hardlink")
        if path.name not in ("plan.json", MARK) and not PRODUCT.fullmatch(path.name):
            raise ValueError("extra material, protected")
        entries[path.name] = info
    if "plan.json" not in entries:
        raise ValueError("no plan")
    plan = json.loads((run / "plan.json").read_bytes())
    if not isinstance(plan, dict):
        raise ValueError("invalid plan")
    expected = plan.get("artifact_sha256")
    if run.name.startswith("pilot-"):
        readback = plan.get("readback")
        expected = {"F4UAWastelandPilot.esp": readback.get("sha256")} if isinstance(readback, dict) else None
    if not isinstance(expected, dict) or not expected or set(entries) - {"plan.json", MARK} != expected.keys():
        raise ValueError("incomplete product list")
    if any(digest(run / name) != value for name, value in expected.items()):
        raise ValueError("product hash mismatch")
    key = digest(run / "plan.json")
    marked = MARK in entries
    if marked and (run / MARK).read_bytes() != token(run, key):
        raise ValueError("stale release marker")
    return key, marked, entries["plan.json"].st_mtime_ns, sum(f.st_size for f in entries.values())


def token(run, key):
    return f"passed {run.name} {key}\n".encode("ascii")


def untracked(root, run):
    check = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", run.relative_to(root).as_posix()],
                           stdout=subprocess.PIPE, check=True)
    if check.stdout:
        raise ValueError(f"tracked files protected: {run}")


def execute(root, args):
    build = root / "build"
    phase = build / "phase4"
    if not build.exists() and not args.passed:
        print("No build directory")
        return
    plain(build)
    if not args.passed:
        inventory(build)
    if not phase.exists() and not args.passed:
        return
    plain(phase)
    target = phase / args.passed if args.passed else None
    if target:
        key, marked, _, _ = inspect(target)
        if args.safe or args.mark:
            untracked(root, target)
        if args.mark:
            if not marked:
                with (target / MARK).open("xb") as stream:
                    stream.write(token(target, key))
            print(f"Released for future cleanup: {target.name}")
            return
    groups = defaultdict(list)
    for run in sorted(phase.iterdir()):
        match = RUN.fullmatch(run.name)
        if not match:
            continue
        try:
            key, marked, stamp, size = inspect(run)
        except (ValueError, OSError) as exc:
            if run == target:
                raise
            print(f"SKIP {run.name}: {exc}")
            continue
        groups[match[1], key].append((marked or run == target, -stamp, run, size))

    before = shutil.disk_usage(root).free
    for (_, key), copies in groups.items():
        # Unreleased outputs are always retained. Prefer them as the surviving copy.
        copies.sort(key=lambda item: (item[1], item[2]) if args.keep_last else (item[0], item[1], item[2]))
        keeper = copies[0][2]
        for index, (released, _, run, size) in enumerate(copies):
            if target and run != target:
                continue
            if not released or index < (args.keep_last or 1):
                print(f"KEEP {run.name}")
                continue
            print(f"Duplicate {run.name} ({size:,} bytes), keeping {keeper.name}")
            if args.safe:
                untracked(root, run)
                files = list(run.iterdir())
                current_key, marked, _, _ = inspect(run)
                if inspect(keeper)[0] != key or current_key != key or not (marked or run == target):
                    raise ValueError("copy or marker changed")
                # Never recursively delete. Only remove the verified flat file set.
                for path in files:
                    if path.name != MARK and path.name != "plan.json" and not PRODUCT.fullmatch(path.name):
                        raise ValueError("directory changed")
                    plain(path)
                    path.unlink()
                run.rmdir()
                print(f"REMOVED {run.name}")
    if args.safe:
        print(f"Volume free space change: {shutil.disk_usage(root).free - before:+,} bytes")


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--audit", nargs="?", type=Path, const=root, metavar="ROOT",
                      help="read-only physical inventory of the checkout or specified directory")
    parser.add_argument("--only", metavar="NAME", help="one historical directory with --compact-root")
    mode.add_argument("--verify-retired", action="store_true", help="verify ten archive receipts and Git refs")
    mode.add_argument("--retire-worktree", metavar="NAME", help="archive and retire one listed historical checkout")
    mode.add_argument("--compact-root", action="store_true", help="preview historical root consolidation")
    mode.add_argument("--organize", action="store_true", help="preview stable build layout")
    parser.add_argument("--retire", metavar="NAME", help="one obsolete build directory to consolidate")
    parser.add_argument("--apply", metavar="PLAN_SHA256", help="execute the exact reviewed organization plan")
    mode.add_argument("--safe", action="store_true", help="remove released duplicates")
    mode.add_argument("--dry-run", action="store_true", help="preview only (default)")
    mode.add_argument("--mark", action="store_true", help="queue --passed RUN for later cleanup")
    parser.add_argument("--keep-last", type=int, help="retain newest N copies per identical plan")
    parser.add_argument("--passed", metavar="RUN", help="select a disposable, tested build/phase4 child")
    args = parser.parse_args(argv)
    if args.only is not None and (not args.compact_root or not args.only):
        parser.error("--only requires --compact-root and a directory name")
    if args.retire_worktree == "" or args.retire == "" or args.apply == "":
        parser.error("empty retirement name or plan digest")
    if (args.retire and not args.organize) or (args.apply and not (args.organize or args.compact_root or args.retire_worktree)):
        parser.error("--retire requires --organize, --apply requires --organize or --compact-root")
    if (args.compact_root or args.organize or args.retire_worktree or args.verify_retired) and (args.passed or args.keep_last is not None):
        parser.error("do not combine organization with legacy cleanup options")
    if args.mark and not args.passed:
        parser.error("--mark needs --passed RUN")
    if (args.keep_last is not None and args.keep_last < 1) or (args.passed is not None and not RUN.fullmatch(args.passed)):
        parser.error("expected a Phase 4 run name and positive retention")
    try:
        if args.verify_retired:
            if not __package__:
                sys.path.insert(0, str(ROOT))
            from tools import retire_worktree
            retire_worktree.verify_all(root)
            return
        if args.retire_worktree:
            if not __package__:
                sys.path.insert(0, str(ROOT))
            from tools import retire_worktree
            retire_worktree.run(root, args.retire_worktree, args.apply)
            return
        if args.compact_root:
            if not __package__:
                sys.path.insert(0, str(ROOT))
            from tools import build_root
            build_root.run(root, args.apply, args.only)
            return
        if args.organize:
            if not __package__:
                sys.path.insert(0, str(ROOT))
            from tools import build_layout
            build_layout.run(root, args.retire, args.apply)
            return
        if args.audit is not None:
            if args.passed is not None or args.keep_last is not None:
                parser.error("--audit cannot select cleanup targets")
            if __package__:
                from .disk_audit import report
            else:
                from disk_audit import report
            report(args.audit)
            return
        execute(root, args)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Cleanup stopped: {exc}\n")


if __name__ == "__main__":
    main()
