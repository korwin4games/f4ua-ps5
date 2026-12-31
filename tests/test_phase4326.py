import argparse
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import base_assets, phase4326 as pkg, phase54, project_build


def archive(count=619, extra=False):
    files = {name: bytes(8) for name in pkg.phase4321.audit.table_names(pkg.OWNER)}
    files[b"strings/dlcworkshop01_en.strings"] = (
        struct.pack("<II", count, 2) + b"".join(struct.pack("<II", i, 0) for i in range(count)) + b"x\0")
    if extra:
        files[b"unexpected"] = b"!"
    return base_assets.pack(io.BytesIO(), [], files, extra_headers=[(n, bytes(36)) for n in files])


class ReleasePackage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.build = self.root / "build"
        self.dest = self.build / "phase4/release070-one"
        self.args = argparse.Namespace(action="build", platform="pc", run="one", base=self.build / "base",
                                       dlc=self.build / "dlc", archive2=self.root / "Archive2.exe")
        self.args.dlc.mkdir(parents=True)
        for context in (patch.object(phase54, "ROOT", self.root), patch.dict(pkg.BASE),
                        patch.dict(pkg.run_profile.WW)):
            context.start()
            self.addCleanup(context.stop)
        for target, names in phase54.NAMES.items():
            folder = self.args.base / target / "Data"
            folder.mkdir(parents=True)
            for name in names:
                data = b"base" if name == phase54.PLUGIN else archive(3)
                pkg.BASE[name] = pkg.sha(data)
                (folder / name).write_bytes(data)
        self.input(pkg.ESP, b"module")
        self.input(pkg.GENERAL, archive())

    def input(self, name, blob):
        pkg.run_profile.WW[name] = pkg.sha(blob)
        (self.args.dlc / name).write_bytes(blob)

    def test_pc_zip_isolated_and_repeatable(self):
        (self.args.dlc / "F4UAWastelandCompat.esp").write_bytes(b"old")
        (self.args.dlc / "F4UAWastelandPilot.esp").write_bytes(b"pilot")
        pkg.run(self.args)
        for label, names in (("Base", phase54.NAMES["pc"]), ("Wasteland", (pkg.ESP, pkg.GENERAL))):
            with zipfile.ZipFile(self.dest / f"pc/F4UA{label}-0.7.0.zip") as z:
                self.assertEqual(z.namelist(), list(names))
                for name in names:
                    self.assertEqual(z.read(name), (self.dest / "ck" / label.lower() / "Data" / name).read_bytes())
        self.args.run = "two"
        pkg.run(self.args)
        self.assertEqual((self.dest / "SHA256SUMS").read_bytes(),
                         (self.dest.parent / "release070-two/SHA256SUMS").read_bytes())

    def test_all_platform_selection(self):
        self.args.platform = "all"
        with patch.object(phase54, "build_xbox_archive", return_value=archive()):
            pkg.run(self.args)
            self.args.action = "verify"
            pkg.run(self.args)
        targets = json.loads((self.dest / "manifest.json").read_bytes())["ck_selection"]
        for target, name in (("pc", pkg.GENERAL), ("xbox", pkg.XBOX), ("ps5", pkg.PS)):
            self.assertEqual(targets[target]["wasteland"], [pkg.ESP, name])
            self.assertEqual((self.dest / "ck/wasteland/Data" / name).read_bytes(), archive())
        self.assertEqual(targets["ps5"]["base"][-1], phase54.PLAYSTATION_ARCHIVE)

    def test_bad_xbox(self):
        self.args.platform = "all"
        with patch.object(phase54, "build_xbox_archive", return_value=archive(618)):
            self.assertRaisesRegex(ValueError, "PC/Xbox", pkg.run, self.args)
        self.assertFalse(self.dest.exists())

    def test_wrong_tables(self):
        for data in (archive(618), archive(extra=True)):
            self.input(pkg.GENERAL, data)
            self.assertRaises(ValueError, pkg.run, self.args)
            self.assertFalse(self.dest.exists())

    def test_reject_bad_input(self):
        (self.args.dlc / pkg.ESP).write_bytes(b"changed")
        self.assertRaisesRegex(ValueError, "SHA-256", pkg.run, self.args)
        self.assertFalse(self.dest.exists())

    def test_reject_reuse_traversal_and_drift(self):
        pkg.run(self.args)
        self.assertRaisesRegex(ValueError, "already exists", pkg.run, self.args)
        self.args.action = "verify"
        extra = self.dest / "ck/base/Data/other.esp"
        extra.touch()
        self.assertRaises(ValueError, pkg.run, self.args)
        extra.unlink()
        (self.dest / "manifest.json").write_bytes(b"changed")
        self.assertRaises(ValueError, pkg.run, self.args)
        self.args.run = "../outside"
        self.assertRaisesRegex(ValueError, "invalid run", pkg.run, self.args)

    def test_launcher(self):
        with patch.object(project_build.subprocess, "run") as call:
            call.return_value.returncode = 7
            self.assertEqual(project_build.launch(["package070", "verify"]), 7)
            self.assertEqual(call.call_args.args[0][1:], ["-m", "tools.phase4326", "verify"])
