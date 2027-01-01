"""Use a disposable synthetic checkout. No access to the installed game."""
import gzip
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_layout as layout, current_package
from tools.phase12_inputs import sha


class Layout(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.build = base = self.root / "build"
        self.art = base / "artifacts"
        self.art.mkdir(parents=True)
        (base / "profiles").mkdir()
        self.old = base / "phase4" / layout.package070.LABEL
        data = self.old / "ck/Data"
        data.mkdir(parents=True)
        payload = {n: n.encode() for n in current_package.ALL}
        for name, blob in payload.items():
            (data / name).write_bytes(blob)
        zipfile = self.old / layout.package070.ZIP
        zipfile.parent.mkdir()
        zipfile.write_bytes(b"zip")
        pins = {k: sha(v) for k, v in payload.items()}
        sums = {"ck/Data/" + k: v for k, v in pins.items()}
        sums[layout.package070.ZIP] = sha(b"zip")
        raw = layout.encode({"sha256": sums})
        (self.old / "manifest.json").write_bytes(raw)
        sums["manifest.json"] = sha(raw)
        (self.old / "SHA256SUMS").write_bytes("".join(f"{v}  {k}\n" for k, v in sorted(sums.items())).encode())
        for ctx in (patch.dict(layout.BASELINE_SHA256, pins), patch.object(layout, "PC_ZIP", sha(b"zip")),
                    patch.object(layout.rp, "idle")):
            ctx.start()
            self.addCleanup(ctx.stop)
        current_package.publish(base, "released", payload)

    def token(self, name=None):
        return sha(layout.encode(layout.plan(self.root, name)))

    def migrate(self):
        layout.run(self.root, None, self.token())

    def test_preview_move_and_repeat(self):
        layout.run(self.root, None, None)
        self.assertTrue(self.old.exists())
        self.assertFalse((self.art / "baseline").exists())
        self.migrate()
        self.assertFalse(self.old.exists())
        data = self.art / "baseline/ck/Data"
        self.assertEqual({p.name: p.read_bytes() for p in data.iterdir()},
                         current_package.read_current(self.build / "current")[1])
        self.assertFalse(layout.plan(self.root, None)["moves"])

    def test_duplicate_removal_preserves_one_verified_object_and_map(self):
        self.migrate()
        folder = self.build / "phase4/old"
        folder.mkdir()
        for name in ("one", "two"):
            (folder / name).write_bytes(b"saved")
        digest = self.token("phase4")
        layout.run(self.root, "phase4", digest)
        self.assertFalse(folder.parent.exists())
        mapping = json.loads((self.build / "evidence/migration" / digest / "legacy-paths.json").read_bytes())
        self.assertEqual(len(mapping), 2)
        self.assertEqual(len(set(mapping.values())), 1)
        self.assertEqual(gzip.decompress((self.build / mapping["phase4/old/one"]).read_bytes()), b"saved")

    def test_stable_fonts_and_single_file(self):
        fonts = self.build / "phase52-fonts"
        fonts.mkdir()
        (fonts / "OFL.txt").write_bytes(b"fixture")
        self.migrate()
        self.assertEqual(layout.phase53.default_font_dir(self.root), self.art / "inputs/fonts")
        old = self.build / "old.log"
        old.write_bytes(b"example")
        layout.run(self.root, old.name, self.token(old.name))
        self.assertFalse(old.exists())

    def test_pending_and_wrong_baseline(self):
        pending = self.build / "profile-state/pending.json"
        pending.touch()
        with self.assertRaisesRegex(ValueError, "pending"):
            self.migrate()
        pending.unlink()
        (self.old / layout.package070.ZIP).write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "ZIP"):
            self.migrate()
        self.assertTrue(self.old.exists())

    def test_change_after_preview_and_corrupt_object(self):
        self.migrate()
        file = self.build / "phase4/a"
        file.write_bytes(b"first")
        token = self.token("phase4")
        file.write_bytes(b"second")
        with self.assertRaisesRegex(ValueError, "stale"):
            layout.run(self.root, "phase4", token)
        digest = sha(b"second")
        obj = self.art / "legacy/objects" / digest[:2] / (digest + ".gz")
        obj.parent.mkdir(parents=True)
        obj.write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "invalid archive"):
            layout.run(self.root, "phase4", self.token("phase4"))
        self.assertEqual(file.read_bytes(), b"second")

    def test_protected_and_linked(self):
        self.migrate()
        for name in ("runtime", "profiles", "current", "artifacts", "evidence", "ck-backups", "../build",
                     "phase4/..", "phase4/old/child", ".git"):
            with self.assertRaises(ValueError):
                self.token(name)
        old = self.build / "phase4"
        for name in (".git", "old-backups", "Fallout4.exe", "s.fos", "pending.json"):
            (old / name).touch()
            with self.assertRaises(ValueError):
                self.token("phase4")
            (old / name).unlink()
        (old / "a").touch()
        os.link(old / "a", old / "b")
        with self.assertRaises(ValueError):
            self.token("phase4")

    def test_tracked_files_protected(self):
        self.migrate()
        path = self.build / "phase4/tracked"
        path.touch()
        subprocess.run(["git", "-C", str(self.root), "add", "-f", "--", "build/phase4/tracked"], check=True)
        with self.assertRaisesRegex(ValueError, "tracked files"):
            self.token("phase4")
