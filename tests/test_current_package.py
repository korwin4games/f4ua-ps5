"""Offline tests for the build/current handoff and argument-free launcher."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import current_package as cp, project_build


class CurrentPackage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.build = self.root / "build"
        self.build.mkdir()
        self.data = self.root / "Fallout 4/Data"
        self.data.mkdir(parents=True)
        for path in (self.data / "Fallout4.esm", self.data.parent / "CreationKit.exe",
                     self.data.parent / "Fallout4.exe"):
            path.write_bytes(b"stock")
        self.files = {n: n.encode() for n in cp.ALL}
        self.current = self.build / "current"
        idle = patch.object(cp.rp, "idle")
        idle.start()
        self.addCleanup(idle.stop)

    def test_launcher_has_no_version_or_builder(self):
        with patch.object(project_build.subprocess, "run") as invoke:
            invoke.return_value.returncode = 5
            self.assertEqual(project_build.launch([]), 5)
            invoke.assert_called_once()
            self.assertEqual(invoke.call_args.args[0][1:], ["-B", "-m", "tools.current_package"])

    def test_four_then_three_no_stale_file_in_package(self):
        cp.publish(self.build, "all", self.files)
        with patch.object(cp.pkg, "ROOT", self.root), patch.dict(os.environ, {"F4UA_DATA": str(self.data)}):
            cp.main()
            subset = {n: b"next" + self.files[n] for n in cp.CORE}
            cp.publish(self.build, "subset", subset)
            self.assertEqual(cp.read_current(self.current)[1], subset)
            cp.main()
        for name in self.files:
            self.assertEqual((self.data / name).read_bytes(), subset.get(name, self.files[name]))
        self.assertEqual((self.data / "Fallout4.esm").read_bytes(), b"stock")

    def test_missing_extra_and_corrupt_fail_before_install(self):
        self.assertRaises(ValueError, cp.install, self.build, self.data)
        cp.publish(self.build, "first", self.files)
        folder = self.current / "Data"
        extra = folder / "unknown.esp"
        extra.touch()
        self.assertRaises(ValueError, cp.install, self.build, self.data)
        extra.unlink()
        plugin = folder / cp.pkg.PLUGIN
        plugin.write_bytes(b"bad")
        self.assertRaisesRegex(ValueError, "checksum", cp.install, self.build, self.data)
        plugin.unlink()
        self.assertRaises(ValueError, cp.install, self.build, self.data)
        self.assertEqual(list(self.data.iterdir()), [self.data / "Fallout4.esm"])

    def test_failed_switch_preserves_previous(self):
        cp.publish(self.build, "first", self.files)
        self.assertRaises(ValueError, cp.publish, self.build, "missing", {})
        rename = Path.rename

        def fail_switch(path, dest):
            if path.name == "next":
                raise OSError("simulated switch failure")
            return rename(path, dest)

        with patch.object(Path, "rename", fail_switch):
            self.assertRaises(OSError, cp.publish, self.build, "second", self.files)
        self.assertEqual(cp.read_current(self.current)[0]["package"], "first")
