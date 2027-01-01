import unittest
import zipfile
from unittest.mock import patch

import test_h3_package as fixture
from tools import current_package as cp, package070 as release, phase54 as pkg, ps4_h3 as h3


class ReleasePackage(unittest.TestCase):
    def setUp(self):
        case = self.case = fixture.H3Package()
        self.addCleanup(case.doCleanups)
        case.setUp()
        h3.run("build")
        self.exe = case.build / "Archive2.exe"
        self.exe.write_bytes(b"fixture")
        mock = patch.object(pkg, "build_xbox_archive", side_effect=lambda raw, exe: raw)
        self.xbox = mock.start()
        self.addCleanup(mock.stop)
        self.current = case.build / "current"
        self.original = cp.read_current(self.current)[1]
        self.root = case.parent / release.LABEL

    def test_package_and_install(self):
        cp.install(self.case.build, self.case.data)
        release.run("build", self.exe)
        release.run("verify", self.exe)
        meta, files = cp.read_current(self.current)
        self.assertEqual(set(files), cp.ALL)
        self.assertEqual({k: files[k] for k in cp.CORE}, self.original)
        with zipfile.ZipFile(self.root / release.ZIP) as z:
            self.assertEqual(z.namelist(), list(pkg.NAMES["pc"]))
            for name in z.namelist():
                self.assertEqual(z.read(name), self.original[name])
        cp.install(self.case.build, self.case.data)
        for name, blob in files.items():
            self.assertEqual((self.case.data / name).read_bytes(), blob)

    def test_source_drift(self):
        (self.case.dest / h3.DATA / pkg.PLUGIN).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            release.run("build", self.exe)
        self.xbox.assert_not_called()
        self.assertEqual(cp.read_current(self.current)[1], self.original)

    def test_wrong_xbox(self):
        self.xbox.side_effect = lambda raw, exe: self.original[pkg.PLAYSTATION_ARCHIVE]
        with self.assertRaisesRegex(ValueError, "Xbox contents"):
            release.run("build", self.exe)
        self.assertFalse(self.root.exists())
        self.assertEqual(cp.read_current(self.current)[1], self.original)

    def test_stale_zip(self):
        release.run("build", self.exe)
        (self.root / release.ZIP).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            release.run("verify", self.exe)
