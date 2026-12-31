import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import game_frame as frame


class FrameTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.build = root / "build"
        self.state = self.build / "profile-state"
        tx = "a" * 32
        self.backup = self.state / tx
        self.backup.mkdir(parents=True)
        raw = json.dumps(dict(backup=tx, runtime="full", version=3))
        (self.state / "pending.json").write_text(raw)
        (self.backup / "inventory.json").write_text(raw)
        self.target = (42, 123, self.build / "runtime/full/Fallout4.exe")
        for mock in (patch.object(frame.keys, "ROOT", root),
                     patch.object(frame.keys, "target", return_value=self.target),
                     patch.object(frame, "capture", return_value=b"image")):
            mock.start()
            self.addCleanup(mock.stop)

    def test_bitmap(self):
        result = frame.bitmap(2, 1, bytes(range(8)))
        self.assertEqual(result[:2], b"BM")
        self.assertEqual(len(result), 62)
        for data in (bytes(8), bytes(7), bytes([0, 0, 0, 255, 0, 0, 0, 0])):
            with self.assertRaises(ValueError):
                frame.bitmap(2, 1, data)

    def test_capture_unique(self):
        for _ in range(2):
            frame.save(None, 123, "codsworth")
        self.assertEqual(len(list(self.build.rglob("*.bmp"))), 2)

    def test_lost_focus(self):
        frame.keys.target.side_effect = [self.target, (2, 123, self.target[2])]
        with self.assertRaises(ValueError):
            frame.save(None, 123, "scene")
        self.assertFalse((self.build / "evidence").exists())

    def test_wrong_tree(self):
        frame.keys.target.return_value = (1, 123, Path("vanilla/Fallout4.exe"))
        with self.assertRaises(ValueError):
            frame.save(None, 123, "scene")
        frame.capture.assert_not_called()

    def test_no_arbitrary_output_or_corrupt_transaction(self):
        (self.backup / "inventory.json").write_text("{}")
        for label in ("../escape", "scene"):
            with self.assertRaises(ValueError):
                frame.save(None, 123, label)
        frame.capture.assert_not_called()

    def steam_dir(self):
        folder = self.build / "760/remote/377160/screenshots"
        folder.mkdir(parents=True)
        (folder / "existing.jpg").write_bytes(b"private")
        return folder.resolve()

    def test_steam_frame(self):
        folder = self.steam_dir()
        jpeg = b"\xff\xd8test\xff\xd9"
        with patch.object(frame.keys, "Controller") as key, patch.object(frame.time, "sleep"):
            key.return_value.tap.side_effect = lambda _: (folder / "new.jpg").write_bytes(jpeg)
            frame.save(None, 123, "hire", folder)
            key.return_value.tap.assert_called_once_with("F12")
        self.assertEqual(next((self.build / "evidence").rglob("*.jpg")).read_bytes(), jpeg)
        self.assertEqual((folder / "existing.jpg").read_bytes(), b"private")

    def test_steam_rejects_old_or_wrong_directory(self):
        folder = self.steam_dir()
        with patch.object(frame.keys, "Controller") as key, patch.object(frame.time, "sleep"):
            with self.assertRaises(ValueError):
                frame.save(None, 123, "scene", folder.parent)
            key.assert_not_called()
            with self.assertRaisesRegex(ValueError, "no completed"):
                frame.save(None, 123, "scene", folder)

    def test_steam_ambiguous(self):
        folder = self.steam_dir()
        with patch.object(frame.keys, "Controller") as key, patch.object(frame.time, "sleep"):
            key.return_value.tap.side_effect = lambda _: [(folder / k).touch() for k in ("a.jpg", "b.jpg")]
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                frame.save(None, 123, "scene", folder)
