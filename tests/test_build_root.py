import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_root as br, cleanup, doctor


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

    def test_real_worktree_ignored_data_and_repeat(self):
        tree = self.build / "pm173"
        br.git(self.root, "worktree", "add", "-q", "--detach", str(tree), "HEAD")
        (tree / "build").mkdir()
        (tree / "build/save.fos").write_bytes(b"test")
        head = br.tree_state(tree)
        cleanup.main(["--compact-root"], root=self.root)
        self.assertTrue(tree.exists())
        cleanup.main(["--compact-root", "--apply", self.token()], root=self.root)
        dst = self.build / br.DEST["pm173"]
        self.assertEqual(br.tree_state(dst), head)
        self.assertEqual((dst / "build/save.fos").read_bytes(), b"test")
        self.assertEqual((self.build / "evidence/history/workshop/report").read_bytes(), b"test")
        self.assertFalse(tree.exists())
        self.assertEqual(br.plan(self.root)["entries"], [])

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
