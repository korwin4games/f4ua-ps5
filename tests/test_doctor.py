import json
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import doctor


class DoctorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / ".git").mkdir()
        for name in ("vanilla", "full"):
            self.game(self.root / "build/runtime" / name)

    def game(self, path):
        (path / "Data").mkdir(parents=True)
        (path / "Data/Fallout4.esm").touch()
        (path / "Fallout4.exe").touch()

    def run_check(self, minimum=0, **kwargs):
        with patch.object(doctor, "owners", **kwargs), patch.object(
                doctor, "git_state", return_value=[self.root]), patch.object(
                doctor, "resources", return_value="ok"), patch("sys.stdout", new=io.StringIO()):
            return doctor.diagnose(self.root, None, minimum)

    def test_normal_layout_no_state_creation(self):
        self.assertEqual(self.run_check(), 0)
        self.assertFalse((self.root / "build/profile-state").exists())

    def test_pending_preserved(self):
        journal = self.root / "build/profile-state/pending.json"
        journal.parent.mkdir()
        journal.write_bytes(b"invalid")
        self.assertEqual(self.run_check(), 2)
        self.assertEqual(journal.read_bytes(), b"invalid")

    def test_owner_mismatch_blocks(self):
        self.assertEqual(self.run_check(side_effect=ValueError("mismatch")), 2)

    def test_untrusted_owner_input(self):
        for value in (None, "CodexSandboxOffline", "S-1-5-21-1-1-1-1;cmd"):
            with self.assertRaises(ValueError):
                doctor.owners(self.root, value)

    def test_space(self):
        self.assertEqual(self.run_check(10**12), 2)

    def test_extra_and_partial(self):
        self.game(self.root / "old")
        self.assertEqual(self.run_check(), 1)
        (self.root / "old/Fallout4.exe").unlink()
        self.assertEqual(self.run_check(), 1)

    def test_nested_tree_and_hardlinks(self):
        target = self.root / "build/old"
        target.mkdir()
        os.link(self.root / "build/runtime/full/Fallout4.exe", target / "Fallout4.exe")
        games, data, _, errors = doctor.inventory([self.root, target])
        self.assertEqual((len(games), len(data), errors), (3, 2, []))

    def test_missing_worktree(self):
        self.assertTrue(doctor.inventory([self.root, self.root / "gone"])[3])

    def test_real_git_read_only(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=Test", "-c",
                        "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                        "commit", "--allow-empty", "-qm", "fixture"], check=True)
        with patch("sys.stdout", new=io.StringIO()):
            self.assertEqual(doctor.git_state(self.root), [self.root])

    def reviewed(self):
        marker = self.root / "build/artifacts/inputs/Data/Fallout4.esm"
        marker.parent.mkdir(parents=True)
        marker.write_bytes(b"stock")
        profile = self.root / "build/profiles"
        profile.mkdir()
        (profile / "resource-only.json").write_text(json.dumps({
            marker.relative_to(self.root).as_posix(): doctor.rp.file_sha(marker)}))
        return marker

    def test_reviewed_single_resource(self):
        marker = self.reviewed()
        self.assertEqual(self.run_check(), 0)
        marker.write_bytes(b"changed")
        self.assertEqual(self.run_check(), 2)

    def test_never_exempt_pair(self):
        marker = self.reviewed()
        (marker.parent.parent / "Fallout4.exe").touch()
        self.assertEqual(self.run_check(), 2)

    def test_reviewed_master_with_archives(self):
        marker = self.reviewed()
        (marker.parent / "Fallout4 - Interface.ba2").touch()
        self.assertEqual(self.run_check(), 2)
