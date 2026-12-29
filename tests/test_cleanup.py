import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.cleanup import main, MARK, ROOT


class Cleanup(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.phase = self.root / "build/phase4"
        self.file = "F4UABase.esp"
        self.a = self.make("a", 1)
        self.b = self.make("b", 2)

    def make(self, name, date):
        run = self.phase / ("workshop-" + name)
        run.mkdir(parents=True)
        (run / self.file).write_bytes(b"fake")
        plan = {"artifact_sha256": {self.file: hashlib.sha256(b"fake").hexdigest()}}
        path = run / "plan.json"
        path.write_text(json.dumps(plan))
        os.utime(path, (date * 86400, date * 86400))
        return run

    def cli(self, *args):
        main(list(args), self.root)

    def test_preview_and_unmarked(self):
        self.cli()
        self.cli("--dry-run", "--passed", self.a.name)
        self.cli("--safe")
        self.assertFalse((self.a / MARK).exists())
        self.assertTrue(self.a.exists() and self.b.exists())

    def test_single_run_only(self):
        c = self.make("c", 3)
        self.cli("--mark", "--passed", self.a.name)
        self.cli("--safe", "--passed", c.name)
        self.assertFalse(c.exists())
        self.assertTrue(self.a.exists() and self.b.exists())

    def test_retention_and_last_copy(self):
        c = self.make("c", 3)
        for run in (self.a, self.b, c):
            self.cli("--mark", "--passed", run.name)
        self.cli("--keep-last", "2")
        self.assertTrue(self.a.exists())
        self.cli("--safe", "--keep-last", "2")
        self.assertFalse(self.a.exists())
        self.assertTrue(self.b.exists() and c.exists())
        self.cli("--safe")
        self.cli("--safe")
        self.assertEqual(list(self.phase.iterdir()), [c])

    def test_corrupt_keeper(self):
        (self.b / self.file).write_bytes(b"wrong")
        self.cli("--safe", "--passed", self.a.name)
        self.assertTrue(self.a.exists())

    def test_evidence_and_git(self):
        evidence = self.a / "SHA256SUMS"
        evidence.touch()
        with self.assertRaises(SystemExit):
            self.cli("--safe", "--passed", self.a.name)
        evidence.unlink()
        subprocess.run(["git", "-C", str(self.root), "add", "-f", str(self.a)], check=True)
        with self.assertRaises(SystemExit):
            self.cli("--safe", "--passed", self.a.name)
        self.assertTrue(self.a.exists())

    def test_hardlink(self):
        os.link(self.a / self.file, self.root / "untouched")
        with self.assertRaises(SystemExit):
            self.cli("--safe", "--passed", self.a.name)
        self.assertTrue(self.a.exists())

    def test_link(self):
        try:
            (self.a / "link").symlink_to(self.b, target_is_directory=True)
        except OSError:
            self.skipTest("symlink creation unavailable")
        with self.assertRaises(SystemExit):
            self.cli("--safe", "--passed", self.a.name)
        self.assertTrue(self.b.exists())

    def test_invalid_paths(self):
        for args in [("--keep-last", "0"), ("--dry-run", "--safe"), ("--mark",),
                     ("--passed", "../local"), ("--passed", "workshop-../files")]:
            with self.assertRaises(SystemExit):
                self.cli(*args)

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_launcher(self):
        ret = subprocess.run([str(ROOT / "cleanup.cmd"), "--help"], cwd=self.root,
                             env={**os.environ, "F4UA_PYTHON": sys.executable}, capture_output=True)
        self.assertEqual(ret.returncode, 0)
        self.assertIn(b"--dry-run", ret.stdout)
