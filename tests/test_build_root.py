import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_root as br, cleanup, doctor, retire_worktree as retire


class Root(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.build = self.root / "build"
        self.state = self.build / "profile-state"
        self.state.mkdir(parents=True)
        (self.build / "artifacts/baseline").mkdir(parents=True)
        self.old = self.build / "phase4"
        self.old.mkdir()
        (self.old / "report").write_bytes(b"test")
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / ".gitignore").write_text("/build/\n")
        br.git(self.root, "add", ".gitignore")
        br.git(self.root, "-c", "user.name=Test", "-c", "user.email=test@example.org",
               "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
        ctx = patch.object(br.rp, "idle")
        ctx.start()
        self.addCleanup(ctx.stop)

    def token(self):
        return hashlib.sha256(br.encode(br.plan(self.root))).hexdigest()

    def checkout(self, moved=False):
        tree = self.build / (br.DEST["pm173"] if moved else "pm173")
        tree.parent.mkdir(exist_ok=True)
        br.git(self.root, "worktree", "add", "-q", "--detach", str(tree), "HEAD")
        (tree / "build").mkdir()
        (tree / "build/save.fos").write_bytes(b"test")
        return tree

    def pin(self):
        return hashlib.sha256(br.encode(retire.plan(self.root, "pm173"))).hexdigest()

    def test_real_worktree_ignored_data_and_repeat(self):
        tree = self.checkout()
        (tree / "extra.txt").write_bytes(b"test")
        head = br.git(tree, "rev-parse", "HEAD").strip()
        with self.assertRaisesRegex(ValueError, "retire"):
            self.token()
        cleanup.main(["--retire-worktree", "pm173"], root=self.root)
        self.assertTrue(tree.exists())
        token = self.pin()
        cleanup.main(["--retire-worktree", "pm173", "--apply", token], root=self.root)
        self.assertFalse(tree.exists())
        self.assertFalse(br.worktrees(self.root))
        self.assertEqual(br.git(self.root, "rev-parse", "refs/f4ua/retired/pm173/" + head).strip(), head)
        import json, gzip
        mapping = json.loads((self.build / "evidence/migration" / token / "objects.json").read_bytes())
        self.assertEqual(mapping["extra.txt"], mapping["build/save.fos"])
        self.assertEqual(gzip.decompress((self.build / mapping["extra.txt"]).read_bytes()), b"test")
        cleanup.main(["--compact-root", "--apply", self.token()], root=self.root)
        self.assertEqual((self.build / "evidence/history/workshop/report").read_bytes(), b"test")
        self.assertEqual(br.plan(self.root)["entries"], [])

    def test_retire_ten_and_verify_markers(self):
        for name in br.TREES:
            tree = self.build / name
            br.git(self.root, "worktree", "add", "-q", "--detach", str(tree), "HEAD")
            (tree / "build").mkdir()
            (tree / "build/Fallout4.exe").write_bytes(b"asset")
            token = hashlib.sha256(br.encode(retire.plan(self.root, name))).hexdigest()
            retire.run(self.root, name, token)
        folder = self.build / "profiles"
        folder.mkdir()
        digest = hashlib.sha256(b"asset").hexdigest()
        (folder / "resource-only.json").write_bytes(br.encode({"build/pm173/build/Fallout4.exe": digest}))
        self.assertEqual(doctor.reviewed_assets(self.root, set(), set()), set())
        cleanup.main(["--verify-retired"], root=self.root)
        retire.object_path(self.build, digest).write_bytes(b"broken")
        with self.assertRaises(ValueError):
            retire.verify_all(self.root)

    def test_moved_worktree(self):
        tree = self.checkout(True)
        retire.run(self.root, "pm173", self.pin())
        self.assertFalse(tree.exists())

    def test_changes_and_lock(self):
        tree = self.checkout()
        token = self.pin()
        (tree / "build/new").touch()
        with self.assertRaisesRegex(ValueError, "stale"):
            retire.run(self.root, "pm173", token)
        br.git(self.root, "worktree", "lock", str(tree))
        with self.assertRaisesRegex(ValueError, "active"):
            self.pin()
        br.git(self.root, "worktree", "unlock", str(tree))
        (tree / ".gitignore").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "tracked changes"):
            self.pin()

    def test_corrupt_object_and_unapproved_name(self):
        tree = self.checkout()
        with self.assertRaises(ValueError):
            retire.plan(self.root, "../pm173")
        digest = hashlib.sha256(b"test").hexdigest()
        retire.object_path(self.build, digest, True).write_bytes(b"broken")
        with self.assertRaises(ValueError):
            retire.run(self.root, "pm173", self.pin())
        self.assertTrue((tree / "build/save.fos").exists())

    def test_blocked_sibling_and_explicit_subset(self):
        (self.build / "phase99").mkdir()
        token = hashlib.sha256(br.encode(br.plan(self.root, "phase4"))).hexdigest()
        cleanup.main(["--compact-root", "--only", "phase4", "--apply", token], root=self.root)
        self.assertFalse(self.old.exists())
        with self.assertRaisesRegex(ValueError, "unclassified"):
            self.token()
        with self.assertRaisesRegex(ValueError, "unknown"):
            br.plan(self.root, "../runtime")

    def test_stale_and_pending(self):
        token = self.token()
        (self.old / "report").write_bytes(b"new")
        with self.assertRaisesRegex(ValueError, "stale"):
            br.run(self.root, token)
        (self.state / "pending.json").touch()
        with self.assertRaisesRegex(ValueError, "pending"):
            self.token()

    def test_occupied_and_unknown(self):
        dst = self.build / br.DEST["phase4"]
        dst.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "occupied"):
            self.token()
        dst.rmdir()
        (self.build / "phase99").mkdir()
        with self.assertRaisesRegex(ValueError, "unclassified"):
            self.token()

    def test_doctor_old_path(self):
        marker = self.old / "Data/Fallout4.esm"
        marker.parent.mkdir()
        marker.write_bytes(b"verified")
        folder = self.build / "profiles"
        folder.mkdir()
        (folder / "resource-only.json").write_bytes(br.encode({"build/phase4/Data/Fallout4.esm": br.rp.file_sha(marker)}))
        br.run(self.root, self.token())
        dst = self.build / br.DEST["phase4"]
        self.assertEqual(doctor.reviewed_assets(self.root, set(), {dst}), {dst})

    def test_plain_directory_is_not_a_junction(self):
        (self.build / br.JUNCTION).mkdir()
        with self.assertRaisesRegex(ValueError, "junction"):
            self.token()

    @unittest.skipUnless(os.name == "nt", "Windows junction")
    def test_move_only_link(self):
        target = self.root / "external"
        target.mkdir()
        (target / "keep").write_bytes(b"unchanged")
        src = self.build / br.JUNCTION
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(src), str(target)], check=True)
        old = os.readlink(src)
        br.run(self.root, self.token())
        self.assertEqual(os.readlink(self.build / br.DEST[br.JUNCTION]), old)
        self.assertEqual((target / "keep").read_bytes(), b"unchanged")
