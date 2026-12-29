import ctypes as c
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call, patch

from tools import game_input as gi


class InputTests(unittest.TestCase):
    def setUp(self):
        self.api = Mock(spec=gi.Windows)
        self.api.foreground.return_value = (41, 123)
        self.api.image.return_value = gi.RUNTIMES[0]
        self.api.busy.return_value = False
        with patch.object(gi, "target", return_value=(41, 123, gi.RUNTIMES[0])):
            self.ctrl = gi.Controller(self.api)

    def test_reject_other_image_and_pid(self):
        self.api.image.return_value = Path("Steam/Fallout4.exe")
        with self.assertRaisesRegex(RuntimeError, "canonical"):
            gi.Controller(self.api)
        with self.assertRaisesRegex(RuntimeError, "PID"):
            gi.Controller(self.api, 124)
        self.api.send.assert_not_called()

    def test_changed_image(self):
        self.api.image.return_value = gi.RUNTIMES[1]
        with self.assertRaisesRegex(RuntimeError, "image"):
            self.ctrl.tap("E")
        self.api.send.assert_not_called()

    def test_wrong_focus_before_down(self):
        self.api.foreground.side_effect = [(41, 123), (42, 123)]
        with self.assertRaises(RuntimeError):
            self.ctrl.tap("W")
        self.api.send.assert_not_called()

    def test_focus_loss_during_hold(self):
        self.api.foreground.side_effect = [(41, 123), (41, 123), (41, 124)]
        with self.assertRaises(RuntimeError):
            self.ctrl.sequence([("W", 1500), ("E", 68)])
        self.assertEqual(self.api.send.call_args_list, [call("W", False), call("W", True)])

    def test_hold_clock(self):
        now = [0.0]
        def advance(dt):
            now[0] += dt

        with patch.object(gi.time, "monotonic", side_effect=lambda: now[0]), patch.object(
                gi.time, "sleep", side_effect=advance):
            self.ctrl.sequence(gi.plan("sequence", ["w:1500", "E"]))
        self.assertAlmostEqual(now[0], 1.635)
        self.assertEqual(self.api.send.call_args_list, [
            call("W", False), call("W", True), call("E", False), call("E", True)])

    def test_release_after_interrupt(self):
        with patch.object(self.ctrl, "wait", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.ctrl.tap("E")
        self.api.send.assert_called_with("E", True)
        self.assertIsNone(self.ctrl.pressed)

    def test_release_retry(self):
        self.api.send.side_effect = [None, OSError(), None]
        with patch.object(self.ctrl, "wait"), self.assertRaises(OSError):
            self.ctrl.sequence([("R", 25)])
        self.assertEqual(self.api.send.call_args_list, [call("R", False), call("R", True), call("R", True)])

    def test_no_release_if_not_pressed(self):
        self.api.busy.return_value = True
        with self.assertRaises(RuntimeError):
            self.ctrl.tap("W")
        self.api.send.assert_not_called()
        self.api.busy.return_value = False
        self.api.send.side_effect = OSError()
        with self.assertRaises(OSError):
            self.ctrl.tap("W")
        self.api.send.assert_called_once_with("W", False)

    def test_limits(self):
        for args in [["W:0"], ["W:5001"], ["W:-1"], ["ALT"], ["E"] * 65, []]:
            with self.assertRaises(ValueError):
                gi.plan("sequence", args)
        self.assertEqual(gi.plan("hold", ["E", "1200"]), [("E", 1200)])
        self.assertEqual(gi.plan("tap", ["Esc"]), [("ESC", 68)])

    def test_packets(self):
        for key in "W A S D E R TAB ENTER ESC SPACE UP DOWN LEFT RIGHT".split():
            packet = gi.packet(key, True)
            self.assertEqual(packet.kind, 1)
            self.assertEqual(packet.payload.keyboard.flags, 11 if key in ("UP", "DOWN", "LEFT", "RIGHT") else 10)
        self.assertEqual(gi.packet("W", False).payload.keyboard.scan, 17)
        self.assertEqual(gi.packet("LEFT", False).payload.keyboard.scan, 75)
        if sys.platform == "win32":
            self.assertEqual(c.sizeof(gi.Input), 40 if c.sizeof(c.c_void_p) == 8 else 28)

    def test_mock_windows(self):
        api = gi.Windows.__new__(gi.Windows)
        api.user = Mock()
        api.user.SendInput.return_value = 1
        api.send("E", False)
        self.assertEqual(api.user.SendInput.call_args.args[2], c.sizeof(gi.Input))
        api.user.SendInput.return_value = 0
        with patch.object(c, "get_last_error", return_value=5, create=True), self.assertRaises(OSError):
            api.send("E", True)

    def test_dry_run(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root, patch.object(gi, "ROOT", Path(root)), patch.object(
                gi, "Windows") as api:
            self.assertEqual(gi.main(["hold", "W", "1500", "--dry-run"]), 0)
            api.assert_not_called()
            self.assertEqual(len(list(Path(root).rglob("*.jsonl"))), 1)
