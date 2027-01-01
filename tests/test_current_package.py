"""Offline tests for the build/current handoff and argument-free launcher."""
import json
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

    def test_rc3_xbox_to_h3_with_three_file_receipt(self):
        xbox = cp.pkg.XBOX_ARCHIVE
        old = b"previous Xbox"
        self.assertEqual(cp.XBOX_UPGRADES["ebc21fa85b5796be6c7eb24bcccf18336bd82d52aca804eaf13b48eafe0de5f9"],
                         "d8437a96a73403960541ae98559449fd7eff1ea31e3056db1f3707dbb9ebc5a1")
        (self.data / xbox).write_bytes(old)
        cp.publish(self.build, "three", {k: self.files[k] for k in cp.CORE})
        cp.install(self.build, self.data)
        receipt = self.build / "profile-state/ck-installed.json"
        self.assertNotIn(xbox, json.loads(receipt.read_bytes())["sha256"])
        cp.publish(self.build, "four", self.files)
        with patch.dict(cp.XBOX_UPGRADES, {cp.sha(self.files[xbox]): cp.sha(old)}):
            cp.install(self.build, self.data)
        self.assertEqual((self.data / xbox).read_bytes(), self.files[xbox])
        self.assertEqual(json.loads(receipt.read_bytes())["sha256"], cp.read_current(self.current)[0]["sha256"])
        backups = list((self.build / "ck-backups").glob("before-*/" + xbox))
        self.assertEqual([p.read_bytes() for p in backups], [old])

    def test_xbox_upgrade_requires_both_digests_and_correct_filename(self):
        xbox = cp.pkg.XBOX_ARCHIVE
        old = b"previous Xbox"
        with patch.dict(cp.XBOX_UPGRADES, {cp.sha(self.files[xbox]): cp.sha(old)}):
            for name, current, incoming in [(xbox, old + b"?", self.files[xbox]),
                                            (xbox, old, b"other"),
                                            (cp.pkg.ARCHIVE, old, self.files[xbox])]:
                with self.subTest(name=name, current=current, incoming=incoming):
                    path = self.data / name
                    path.write_bytes(current)
                    cp.publish(self.build, "four", {**self.files, name: incoming})
                    with self.assertRaisesRegex(ValueError, "Different file"):
                        cp.install(self.build, self.data)
                    self.assertEqual(path.read_bytes(), current)
                    self.assertFalse((self.data / cp.pkg.PLUGIN).exists())
                    self.assertFalse((self.build / "profile-state/ck-installed.json").exists())
                    path.unlink()
