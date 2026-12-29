import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import cleanup, disk_audit


class Audit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name).resolve()
        self.root = self.parent / "test directory"
        self.root.mkdir()
        self.file = self.root / "archive"
        self.file.write_bytes(b"example" * 4096)

    def test_multiple_internal_names_and_external_owner(self):
        os.link(self.file, self.root / "copy")
        os.link(self.file, self.parent / "steam")
        rows, _, errors = disk_audit.scan(self.root)
        self.assertFalse(errors)
        result = rows[-1][1]
        self.assertEqual((result["entries"], result["ids"]), (2, 1))
        self.assertEqual(result["logical"], self.file.stat().st_size * 2)
        self.assertEqual(result["exclusive"], 0)
        self.assertGreater(result["shared"], 0)
        self.assertEqual(result["shared"], result["unique"])

    def test_sibling_links_exclusive_only_at_root(self):
        folder = self.root / "sub"
        folder.mkdir()
        os.link(self.file, folder / "copy")
        rows, _, errors = disk_audit.scan(self.root)
        self.assertFalse(errors)
        child, root = (row for _, row in rows)
        self.assertGreater(root["exclusive"], 0)
        self.assertEqual(root["exclusive"], child["shared"])
        self.assertEqual(child["exclusive"], 0)

    def test_same_local_identifier_different_volumes(self):
        values = {(1, 42): (7, 4096, 1), (2, 42): (7, 8192, 1)}
        result = disk_audit.totals(dict.fromkeys(values, 1), values)
        self.assertEqual(result["exclusive"], 12288)
        self.assertEqual(result["ids"], 2)

    def test_no_traversal(self):
        try:
            (self.root / "loop").symlink_to(self.parent, target_is_directory=True)
        except OSError:
            self.skipTest("symlinks unavailable")
        rows, skipped, errors = disk_audit.scan(self.root)
        self.assertEqual((len(rows), skipped, errors), (1, 1, []))

    def test_partial_result_exits_nonzero(self):
        with patch.object(disk_audit, "metadata", side_effect=PermissionError("locked")):
            with self.assertRaises(SystemExit) as exc:
                cleanup.main(["--audit"], self.root)
            self.assertEqual(exc.exception.code, 1)

    def test_no_cleanup_options(self):
        for option in (["--safe"], ["--dry-run"], ["--mark"], ["--passed", "workshop-run"],
                       ["--keep-last", "1"]):
            with self.assertRaises(SystemExit) as exc:
                cleanup.main(["--audit", *option], self.root)
            self.assertEqual(exc.exception.code, 2)

    def test_explicit_path_read_only(self):
        with patch.object(cleanup, "execute") as delete:
            cleanup.main(["--audit", str(self.root)], self.parent)
            delete.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [self.file])

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_windows_audit(self):
        ret = subprocess.run([str(cleanup.ROOT / "cleanup.cmd"), "--audit", str(self.root)],
                             env={**os.environ, "F4UA_PYTHON": sys.executable},
                             capture_output=True, cwd=self.parent)
        self.assertEqual(ret.returncode, 0, ret.stderr)
        self.assertIn(b"entries=1 ids=1", ret.stdout)
