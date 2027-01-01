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

    def test_rank_taps_only(self):
        for key, scan in (("ALT", 0x38), ("CTRL", 0x1D)):
            self.assertEqual(gi.plan("rank-tap", [key.lower()]), [(key, 68)])
            for up in (True, False):
                packet = gi.packet(key, up).payload.keyboard
                self.assertEqual((packet.scan, packet.flags), (scan, 10 if up else 8))
            for cmd, steps in (("tap", [key]), ("hold", [key, "68"]), ("sequence", [key]),
                               ("rank-tap", [key, "TAB"]), ("rank-tap", [key + ":200"])):
                with self.assertRaises(ValueError):
                    gi.plan(cmd, steps)
            with self.assertRaises(ValueError):
                gi.gesture("aim-tap", [key, "250"])
            with self.assertRaises(ValueError):
                self.ctrl.key_down(key)
            with self.assertRaises(ValueError):
                self.ctrl.rank_tap(key)
        for steps in (["W"], ["CTRL+E"], ["ALT+TAB"], [], ["SHIFT"]):
            with self.assertRaises(ValueError):
                gi.plan("rank-tap", steps)
        self.api.send.assert_not_called()

    def test_rank_tap_duration_and_release(self):
        with patch.object(gi, "target", return_value=(41, 123, gi.RUNTIMES[0])):
            ctrl = gi.Controller(self.api, 123)
        with patch.object(ctrl, "wait") as wait:
            ctrl.rank_tap("CTRL")
            wait.assert_called_once_with(68)
        self.assertEqual(self.api.send.call_args_list, [call("CTRL", False), call("CTRL", True)])
        self.assertIsNone(ctrl.pressed)
        self.api.send.reset_mock()
        self.api.foreground.side_effect = [(41, 123), (41, 123), (42, 124)]
        with self.assertRaises(RuntimeError):
            ctrl.rank_tap("ALT")
        self.assertEqual(self.api.send.call_args_list, [call("ALT", False), call("ALT", True)])
        self.assertIsNone(ctrl.pressed)

    def test_rank_tap_busy_and_release_error(self):
        with patch.object(gi, "target", return_value=(41, 123, gi.RUNTIMES[0])):
            ctrl = gi.Controller(self.api, 123)
        self.api.busy.return_value = True
        with self.assertRaises(RuntimeError):
            ctrl.rank_tap("ALT")
        self.api.send.assert_not_called()
        self.api.busy.return_value = False
        self.api.send.side_effect = [None, OSError(), None]
        with patch.object(ctrl, "wait"), self.assertRaises(OSError):
            ctrl.rank_tap("ALT")
        self.assertEqual(self.api.send.call_args_list, [call("ALT", False), call("ALT", True), call("ALT", True)])
        self.assertIsNone(ctrl.pressed)

    def test_rank_tap_refuses_other_pressed_keys_and_buttons(self):
        api = gi.Windows.__new__(gi.Windows)
        api.user = Mock()
        api.user.MapVirtualKeyW.return_value = 0xA4
        for held in (1, 2, 9, 0x41, 0x73, 0xA3, 0xA4, None):
            api.user.GetAsyncKeyState.side_effect = lambda k: 0x8000 if k == held else 0
            self.assertEqual(api.busy("ALT"), held is not None)

    def test_rank_tap_requires_pid_except_dry_run(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root, patch.object(gi, "ROOT", Path(root).resolve()), patch.object(
                gi, "Windows") as api:
            self.assertEqual(gi.main(["rank-tap", "CTRL"]), 1)
            self.assertEqual(gi.main(["--pid", "0", "rank-tap", "ALT"]), 1)
            self.assertEqual(gi.main(["--dry-run", "rank-tap", "CTRL"]), 0)
            api.assert_not_called()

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
        with tempfile.TemporaryDirectory() as root, patch.object(gi, "ROOT", Path(root).resolve()), patch.object(
                gi, "Windows") as api:
            self.assertEqual(gi.main(["hold", "W", "1500", "--dry-run"]), 0)
            api.assert_not_called()
            self.assertEqual(len(list(Path(root).rglob("*.jsonl"))), 1)

    def test_mouse_packets(self):
        for action, down, up in (("left", 2, 4), ("right", 8, 16)):
            for release, flag in ((False, down), (True, up)):
                packet = gi.mouse_packet(action, release)
                self.assertEqual((packet.kind, packet.payload.mouse.flags), (0, flag))
        move = gi.mouse_packet("move", False, -42, 25).payload.mouse
        self.assertEqual((move.x, move.y, move.flags), (-42, 25, 1))

    def test_gesture_limits(self):
        for cmd, args in (("mouse-click", ["wheel"]), ("mouse-hold", ["left", "5001"]),
                          ("mouse-move", ["-501", "10"]), ("mouse-move", ["0", "0"]),
                          ("aim-click", ["249"]), ("aim-tap", ["ALT", "1200"]),
                          ("mouse-hold", ["right", "-1"]), ("aim-click", ["5001"])):
            with self.assertRaises(ValueError):
                self.ctrl.perform(cmd, args)
        self.api.mouse.assert_not_called()

    def test_aim_tap_clock(self):
        now = [0.0]
        def advance(dt):
            now[0] += dt
        with patch.object(gi.time, "monotonic", side_effect=lambda: now[0]), patch.object(
                gi.time, "sleep", side_effect=advance):
            self.ctrl.perform("aim-tap", ["E", "2500"])
        self.assertAlmostEqual(now[0], 2.5)
        self.assertEqual([item for item in self.api.method_calls if item[0] in ("mouse", "send")],
                         [call.mouse("right", False), call.send("E", False),
                          call.send("E", True), call.mouse("right", True)])

    def test_aim_click_order(self):
        with patch.object(self.ctrl, "wait"):
            self.ctrl.perform("aim-click", ["1500"])
        self.assertEqual(self.api.mouse.call_args_list, [call("right", False), call("left", False),
                                                       call("left", True), call("right", True)])

    def test_mouse_lost_focus(self):
        self.api.foreground.side_effect = [(41, 123), (41, 123), (42, 124)]
        with self.assertRaises(RuntimeError):
            self.ctrl.perform("aim-tap", ["E", "900"])
        self.api.send.assert_not_called()
        self.assertEqual(self.api.mouse.call_args_list, [call("right", False), call("right", True)])

    def test_mouse_interrupt_nested(self):
        with patch.object(self.ctrl, "wait", side_effect=[None, KeyboardInterrupt]), self.assertRaises(KeyboardInterrupt):
            self.ctrl.perform("aim-click", ["500"])
        self.assertEqual(self.api.mouse.call_args_list[-2:], [call("left", True), call("right", True)])

    def test_mouse_release_failure(self):
        self.api.mouse.side_effect = [None, None, OSError(), None, None]
        with patch.object(self.ctrl, "wait"), self.assertRaises(OSError):
            self.ctrl.perform("aim-click", ["500"])
        self.assertEqual(self.api.mouse.call_args_list[-3:], [call("left", True),
                                                            call("left", True), call("right", True)])

    def test_mouse_rejected_down(self):
        self.api.mouse.side_effect = OSError()
        with self.assertRaises(OSError):
            self.ctrl.perform("mouse-click", ["left"])
        self.api.mouse.assert_called_once_with("left", False)

    def test_mouse_busy_or_covered(self):
        self.api.mouse_ready.side_effect = RuntimeError("busy")
        with self.assertRaises(RuntimeError):
            self.ctrl.perform("mouse-move", ["1", "1"])
        self.api.mouse.assert_not_called()

    def test_mouse_guard_windows(self):
        api = gi.Windows.__new__(gi.Windows)
        api.user = Mock()
        api.user.WindowFromPoint.return_value = 41
        def rect(hwnd, result):
            result._obj.right = result._obj.bottom = 100
            return True
        api.user.GetClientRect.side_effect = rect
        api.user.GetAsyncKeyState.side_effect = lambda vk: 0x8000 if vk == 2 else 0
        api.mouse_ready(41, True)
        with self.assertRaises(RuntimeError):
            api.mouse_ready(41, False)
        api.user.WindowFromPoint.return_value = 45
        with self.assertRaises(RuntimeError):
            api.mouse_ready(41, True)

    def test_mouse_cli_dry_run(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root, patch.object(gi, "ROOT", Path(root).resolve()), patch.object(
                gi, "Windows") as api:
            self.assertEqual(gi.main(["mouse-hold", "right", "250"]), 1)
            for cmd in ("mouse-hold right 3000", "mouse-hold left 1000", "mouse-click left",
                        "mouse-move 100 -20", "aim-tap E 2500", "aim-click 1500"):
                self.assertEqual(gi.main(["--dry-run", *cmd.split()]), 0)
            api.assert_not_called()

    def test_mouse_motion(self):
        self.ctrl.perform("mouse-move", ["10", "-25"])
        self.api.mouse.assert_called_once_with("move", False, 10, -25)
