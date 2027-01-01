"""Retire only named historical checkouts after verifying every private file."""
import json
import os
from pathlib import Path
import stat

from tools import build_layout as archive, build_root as br, cleanup, run_profile as rp
from tools.build_root import git, encode
from tools.run_profile import child, directory, regular, require


def locate(root, name):
    require(name in br.TREES, "not an approved historical worktree")
    directory(root, ".git")
    build = directory(root, "build")
    directory(directory(build, "artifacts"), "baseline")
    require(not child(directory(build, "profile-state"), "pending.json").exists(), "pending transaction")
    paths = [build / name, br.destination(build, name)]
    registered = br.worktrees(root)
    found = [p for p in paths if os.path.lexists(p) or p in registered]
    require(len(found) == 1 and found[0] in registered, f"missing or ambiguous checkout: {name}")
    tree = found[0]
    directory(tree.parent, tree.name)
    cleanup.untracked(root, tree)
    require(not any(p != tree and p.is_relative_to(tree) for p in registered), "nested worktree")
    require(not Path.cwd().is_relative_to(tree), "checkout is in use")
    return tree


def state(root, tree):
    regular(tree / ".git")
    require(Path(git(tree, "rev-parse", "--show-toplevel").strip()) == tree, "wrong checkout")
    admin = Path(git(tree, "rev-parse", "--absolute-git-dir").strip()).resolve()
    require(admin.parent == root / ".git/worktrees" and
            Path(regular(admin / "gitdir").read_text(encoding="utf-8").strip()) == tree / ".git",
            "foreign Git metadata")
    for key in ("locked", "index.lock", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD",
                "rebase-apply", "rebase-merge", "sequencer", "BISECT_START", "refs/worktree"):
        require(not os.path.lexists(admin / key), f"active checkout: {key}")
    require(not git(tree, "status", "--porcelain", "--untracked-files=no"), "tracked changes")
    require(all(line.startswith("H ") for line in git(tree, "ls-files", "-v", "-z").split("\0") if line),
            "hidden index flags or conflicts")
    require(not any(line.startswith("160000 ") for line in git(tree, "ls-files", "-s", "-z").split("\0")),
            "submodule checkout")
    return git(tree, "rev-parse", "--verify", "HEAD^{commit}").strip(), git(tree, "rev-parse", "--abbrev-ref", "HEAD").strip()


def scan(tree):
    tracked = set(git(tree, "ls-files", "-z").split("\0"))
    loose = set(git(tree, "ls-files", "--others", "--exclude-standard", "-z").split("\0")) - {""}
    items = {}
    stack = [tree]
    while stack:
        for path in sorted(stack.pop().iterdir()):
            key = path.relative_to(tree).as_posix()
            if key == ".git":
                continue
            require(path.name.lower() not in {".git", "pending.json"}, f"protected: {path}")
            info = cleanup.plain(path)
            if stat.S_ISDIR(info.st_mode):
                require(not os.path.ismount(path), f"mounted directory: {path}")
                stack.append(path)
            elif key not in tracked:
                items[key] = dict(sha256=rp.file_sha(path), size=info.st_size, loose=key in loose)
    require(loose <= items.keys(), "unclassified Git paths")
    return items


def plan(root, name):
    tree = locate(root, name)
    head, branch = state(root, tree)
    return dict(root=str(root), name=name, path=tree.relative_to(root).as_posix(),
                head=head, branch=branch, files=scan(tree))


def object_path(build, digest, create=False):
    parent = directory(build, "artifacts")
    for part in ("legacy", "objects", digest[:2]):
        parent = directory(parent, part, create)
    return child(parent, digest + ".gz")


def verify(build, data):
    for digest in {entry["sha256"] for entry in data["files"].values()}:
        require(archive.unpacked_digest(object_path(build, digest)) == digest, "archive mismatch")


def receipt(folder, name, blob):
    dst = child(folder, name)
    if not dst.exists():
        rp.write(dst, blob)
    require(regular(dst).read_bytes() == blob, f"journal mismatch: {dst}")


def run(root, name, approved):
    root = root.resolve(strict=True)
    data = plan(root, name)
    token = rp.sha(encode(data))
    files = data["files"]
    print(data["path"], data["branch"], data["head"], len(files), "private files,",
          sum(row["size"] for row in files.values()), "logical bytes")
    print("PLAN_SHA256", token)
    if approved is None:
        return
    require(token == approved, "stale retirement plan")
    build = root / "build"
    tree = root / data["path"]
    with rp.lock(directory(build, "profile-state")):
        rp.idle()
        require(plan(root, name) == data, "checkout changed")
        history = directory(directory(build, "evidence", True), "migration", True)
        journal = directory(history, token, True)
        receipt(journal, "worktree.json", encode(data))
        ref = "refs/f4ua/retired/" + name + "/" + data["head"]
        if not git(root, "for-each-ref", "--format=%(refname)", ref).strip():
            git(root, "update-ref", ref, data["head"], "")
        require(git(root, "rev-parse", "--verify", ref).strip() == data["head"], "unprotected commit")
        mapping = {}
        for key, entry in files.items():
            digest = entry["sha256"]
            obj = object_path(build, digest, True)
            archive.preserve(tree / key, obj, digest, reader=plain_source)
            mapping[key] = obj.relative_to(build).as_posix()
        receipt(journal, "objects.json", encode(mapping))
        verify(build, data)
        require(plan(root, name) == data, "checkout changed after preservation")
        rp.idle()
        # Git refuses non-ignored untracked files. Only unlink their verified copies.
        for key, entry in files.items():
            if entry["loose"]:
                src = archive.checked(tree, Path(key).parent) / Path(key).name
                require(rp.file_sha(plain_source(src)) == entry["sha256"] ==
                        archive.unpacked_digest(object_path(build, entry["sha256"])), "changed loose file")
                src.unlink()
        require(locate(root, name) == tree and state(root, tree) == (data["head"], data["branch"]),
                "changed checkout identity")
        require(scan(tree) == {k: v for k, v in files.items() if not v["loose"]}, "late file change")
        git(root, "worktree", "remove", str(tree))
        require(not os.path.lexists(tree) and tree not in br.worktrees(root), "incomplete removal")
        verify(build, data)
        receipt(journal, "complete.json", encode(dict(plan=token, ref=ref, verified=len(files))))
        if tree.parent != build and not any(tree.parent.iterdir()):
            tree.parent.rmdir()
        print("Verified retirement:", journal)


def plain_source(path):
    # Reading an ordinary hardlinked input is safe. Never modify its content.
    require(stat.S_ISREG(cleanup.plain(path).st_mode), "not a regular input")
    return path


def reports(root):
    build = directory(root, "build")
    history = directory(directory(build, "evidence"), "migration")
    for folder in history.iterdir():
        if len(folder.name) != 64 or any(c not in "0123456789abcdef" for c in folder.name):
            continue
        folder = directory(history, folder.name)
        path = child(folder, "worktree.json")
        if not path.exists() or not child(folder, "complete.json").exists():
            continue
        raw = regular(path).read_bytes()
        require(rp.sha(raw) == folder.name, "damaged checkout plan")
        data = json.loads(raw)
        name = data["name"]
        require(name in br.TREES and data["root"] == str(root) and
                data["path"] in ("build/" + name, "build/" + br.DEST[name]), "unexpected checkout plan")
        yield folder, data


def archived_markers(root, missing):
    if not missing:
        return
    build = root / "build"
    for _, data in reports(root):
        for path, digest in list(missing.items()):
            for src in (data["path"], "build/" + data["name"]):
                if not path.startswith(src + "/"):
                    continue
                key = path[len(src) + 1:]
                if data["files"].get(key, {}).get("sha256") == digest and not os.path.lexists(root / src):
                    require(archive.unpacked_digest(object_path(build, digest)) == digest, "bad resource archive")
                    missing.pop(path)
                    break


def verify_all(root):
    root = root.resolve(strict=True)
    build = directory(root, "build")
    require(not br.worktrees(root), "extra registered checkout")
    require(not os.path.lexists(build / "artifacts/trees"), "leftover trees directory")
    seen = set()
    for folder, data in reports(root):
        name = data["name"]
        require(not os.path.lexists(build / name), "old path remains")
        ref = "refs/f4ua/retired/" + name + "/" + data["head"]
        require(git(root, "rev-parse", "--verify", ref + "^{commit}").strip() == data["head"], "missing commit")
        require(regular(folder / "complete.json").read_bytes() ==
                encode(dict(plan=folder.name, ref=ref, verified=len(data["files"]))), "bad receipt")
        mapping = {key: object_path(build, entry["sha256"]).relative_to(build).as_posix()
                   for key, entry in data["files"].items()}
        require(regular(folder / "objects.json").read_bytes() == encode(mapping), "wrong object index")
        verify(build, data)
        seen.add(name)
        print(name, ref, len(mapping), "verified files")
    require(seen == set(br.TREES), f"missing retirement receipts: {sorted(set(br.TREES) - seen)}")
    print("WORKTREES_RETIRED = 10/10")
