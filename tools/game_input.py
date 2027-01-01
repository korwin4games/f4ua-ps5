"""Bounded keyboard and relative mouse input for a foreground Fallout 4 test runtime."""
import argparse
from contextlib import contextmanager
import ctypes as c
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
RUNTIMES = tuple(ROOT / "build/runtime" / name / "Fallout4.exe" for name in ("vanilla", "full"))
MAX_MS = 5000
TAP_MS = 68
SCANS = dict(W=0x11, A=0x1E, S=0x1F, D=0x20, E=0x12, R=0x13,
             TAB=15, ENTER=28, ESC=1, SPACE=57, UP=0xE048, DOWN=0xE050,
             LEFT=0xE04B, RIGHT=0xE04D, GRAVE=41, F5=63, F12=88)
SCANS.update(zip("1234567890", range(2, 12)))
SCANS.update(zip("QWERTYUIOP", range(16, 26)))
SCANS.update(zip("ASDFGHJKL", range(30, 39)))
SCANS.update(zip("ZXCVBNM", range(44, 51)))
# Keep left Alt and left Ctrl out of general taps, holds, sequences and aim-tap.
RANK_SCANS = {"ALT": 0x38, "CTRL": 0x1D}
PACKET_SCANS = SCANS | RANK_SCANS


class Keyboard(c.Structure):
    _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD),
                ("time", w.DWORD), ("extra", c.c_size_t)]


class Mouse(c.Structure):
    _fields_ = [("x", w.LONG), ("y", w.LONG), ("data", w.DWORD), ("flags", w.DWORD),
                ("time", w.DWORD), ("extra", c.c_size_t)]


class Payload(c.Union):
    _fields_ = [("keyboard", Keyboard), ("mouse", Mouse)]


class Input(c.Structure):
    _fields_ = [("kind", w.DWORD), ("payload", Payload)]


def packet(key, up):
    code = PACKET_SCANS[key]
    flags = 8 | (1 if code > 255 else 0) | (2 if up else 0)
    return Input(1, Payload(keyboard=Keyboard(0, code & 255, flags, 0, 0)))


MOUSE_COMMANDS = ("mouse-hold", "mouse-click", "mouse-move", "aim-tap", "aim-click")
BUTTONS = {"left": (2, 4), "right": (8, 16)}
MAX_MOVE = 500


def mouse_packet(action, up=False, dx=0, dy=0):
    if action == "move":
        if up or not 0 < max(abs(dx), abs(dy)) <= MAX_MOVE:
            raise ValueError("Invalid relative motion")
        flags = 1
    elif action in BUTTONS and dx == dy == 0:
        flags = BUTTONS[action][int(up)]
    else:
        raise ValueError("Invalid mouse event")
    return Input(0, Payload(mouse=Mouse(dx, dy, 0, flags, 0, 0)))


def gesture(command, args):
    if command == "mouse-move" and len(args) == 2:
        dx, dy = map(int, args)
        mouse_packet("move", dx=dx, dy=dy)
        return dict(move=(dx, dy))
    if command == "mouse-click" and len(args) == 1:
        args = [*args, str(TAP_MS)]
        command = "mouse-hold"
    if command == "mouse-hold" and len(args) == 2 and args[0].lower() in BUTTONS:
        ms = int(args[1])
        if 1 <= ms <= MAX_MS:
            return dict(button=args[0].lower(), ms=ms)
    if ((command == "aim-click" and len(args) == 1) or
            (command == "aim-tap" and len(args) == 2 and args[0].upper() in SCANS)):
        ms = int(args[-1])
        if 250 <= ms <= MAX_MS:
            return dict(button="right", ms=ms, during="click" if command == "aim-click" else args[0].upper())
    raise ValueError("Invalid mouse gesture, key or duration")


class Windows:
    def __init__(self):
        user = c.WinDLL("user32", use_last_error=True)
        kernel = c.WinDLL("kernel32", use_last_error=True)
        for lib, name, result, args in (
            (user, "GetForegroundWindow", w.HWND, []),
            (user, "GetCursorPos", w.BOOL, [c.POINTER(w.POINT)]),
            (user, "WindowFromPoint", w.HWND, [w.POINT]),
            (user, "ScreenToClient", w.BOOL, [w.HWND, c.POINTER(w.POINT)]),
            (user, "GetClientRect", w.BOOL, [w.HWND, c.POINTER(w.RECT)]),
            (user, "GetWindowThreadProcessId", w.DWORD, [w.HWND, c.POINTER(w.DWORD)]),
            (user, "GetAsyncKeyState", c.c_short, [c.c_int]),
            (user, "MapVirtualKeyW", w.UINT, [w.UINT, w.UINT]),
            (user, "SendInput", w.UINT, [w.UINT, c.POINTER(Input), c.c_int]),
            (kernel, "OpenProcess", w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]),
            (kernel, "CloseHandle", w.BOOL, [w.HANDLE]),
            (kernel, "QueryFullProcessImageNameW", w.BOOL,
             [w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD)]),
        ):
            fn = getattr(lib, name)
            fn.argtypes, fn.restype = args, result
        self.user, self.kernel = user, kernel

    def foreground(self):
        window = self.user.GetForegroundWindow()
        pid = w.DWORD()
        if not window or not self.user.GetWindowThreadProcessId(window, c.byref(pid)) or not pid.value:
            raise RuntimeError("No foreground process")
        return window, pid.value

    def image(self, pid):
        handle = self.kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            raise c.WinError(c.get_last_error())
        try:
            buf = c.create_unicode_buffer(32768)
            size = w.DWORD(len(buf))
            if not self.kernel.QueryFullProcessImageNameW(handle, 0, buf, c.byref(size)):
                raise c.WinError(c.get_last_error())
            return Path(buf.value)
        finally:
            self.kernel.CloseHandle(handle)

    def busy(self, key):
        vk = self.user.MapVirtualKeyW(PACKET_SCANS[key], 3)
        if key in RANK_SCANS:
            # A modifier must not turn a held key or mouse button into a shortcut.
            return not vk or any(self.user.GetAsyncKeyState(k) & 0x8000 for k in range(1, 255))
        return not vk or any(self.user.GetAsyncKeyState(k) & 0x8000
                             for k in (vk, 16, 17, 18, 91, 92))

    def mouse_ready(self, window, aiming):
        point, rect = w.POINT(), w.RECT()
        if (not self.user.GetCursorPos(c.byref(point)) or self.user.WindowFromPoint(point) != window
                or not self.user.ScreenToClient(window, c.byref(point))
                or not self.user.GetClientRect(window, c.byref(rect))
                or not (0 <= point.x < rect.right and 0 <= point.y < rect.bottom)):
            raise RuntimeError("Cursor outside game client or covered")
        if any(self.user.GetAsyncKeyState(vk) & 0x8000 for vk in (1, 4, 5, 6, 16, 17, 18, 91, 92)):
            raise RuntimeError("Mouse button or modifier busy")
        if bool(self.user.GetAsyncKeyState(2) & 0x8000) != aiming:
            raise RuntimeError("Unexpected right button state")

    def mouse(self, *args):
        event = mouse_packet(*args)
        if self.user.SendInput(1, c.byref(event), c.sizeof(event)) != 1:
            raise OSError(f"Mouse SendInput failed: {c.get_last_error()}")

    def send(self, key, up):
        event = packet(key, up)
        if self.user.SendInput(1, c.byref(event), c.sizeof(event)) != 1:
            raise OSError(f"SendInput failed for {key}, up={up}, error={c.get_last_error()}")


def target(api, pid=None):
    window, actual = api.foreground()
    if pid is not None and actual != pid:
        raise RuntimeError("Unexpected foreground PID")
    image = api.image(actual)
    if image not in RUNTIMES or image.resolve(strict=True) != image:
        raise RuntimeError("Not a canonical test executable")
    if not (ROOT / ".git").is_dir() or any(
            p.lstat().st_file_attributes & 1024 for p in (image, *image.parents)):
        raise RuntimeError("Require the original checkout without redirected paths")
    return window, actual, image


def plan(command, args):
    if command == "rank-tap":
        if len(args) != 1 or args[0].upper() not in RANK_SCANS:
            raise ValueError("Expected rank-tap ALT or rank-tap CTRL")
        return [(args[0].upper(), TAP_MS)]
    if command == "hold" and len(args) == 2:
        args = [args[0] + ":" + args[1]]
    elif command == "tap" and len(args) == 1 and ":" not in args[0]:
        pass
    elif command != "sequence":
        raise ValueError("Expected tap KEY, hold KEY MS or sequence KEY[:MS] ...")
    if not 1 <= len(args) <= 64:
        raise ValueError("Expected 1 to 64 steps")
    result = []
    for item in args:
        key, sep, ms = item.upper().partition(":")
        duration = int(ms) if sep else TAP_MS
        if key not in SCANS or not 1 <= duration <= MAX_MS:
            raise ValueError("Unsupported key or duration")
        result.append((key, duration))
    return result


class Controller:
    def __init__(self, api, pid=None):
        self.api, self.identity = api, target(api, pid)
        self.pinned_pid = pid
        self.pressed = None

    def check(self):
        if self.api.foreground() != self.identity[:2]:
            raise RuntimeError("Foreground window or PID changed")

    def key_down(self, key):
        if key not in SCANS:
            raise ValueError("Invalid key")
        self._press(key)

    def _press(self, key):
        self.check()
        if self.pressed or self.api.busy(key):
            raise RuntimeError("Key or modifier already down")
        if self.api.image(self.identity[1]) != self.identity[2]:
            raise RuntimeError("Process image changed")
        self.check()
        self.pressed = key
        try:
            self.api.send(key, False)
        except OSError:
            self.pressed = None  # SendInput inserted zero events
            raise

    def key_up(self):
        if self.pressed:
            self.api.send(self.pressed, True)
            self.pressed = None

    def wait(self, ms):
        end = time.monotonic() + ms / 1000
        while True:
            self.check()
            left = end - time.monotonic()
            if left <= 0:
                return
            time.sleep(min(left, 0.005))

    def hold(self, key, ms):
        if key not in SCANS or type(ms) is not int or not 1 <= ms <= MAX_MS:
            raise ValueError("Invalid key or duration")
        try:
            self.key_down(key)
            self.wait(ms)
        finally:
            self.key_up()

    def tap(self, key):
        self.hold(key, TAP_MS)

    def rank_tap(self, key):
        if key not in RANK_SCANS or not self.pinned_pid or self.pinned_pid != self.identity[1]:
            raise ValueError("Rank taps require ALT or CTRL and the runner PID")
        if self.pressed:
            raise RuntimeError("Input already active")
        try:
            self._press(key)
            self.wait(TAP_MS)
        finally:
            try:
                self.key_up()
            except OSError:
                self.key_up()
                raise
        self.check()

    def mouse_guard(self, aiming=False):
        self.check()
        if self.api.image(self.identity[1]) != self.identity[2]:
            raise RuntimeError("Process image changed")
        self.api.mouse_ready(self.identity[0], aiming)
        self.check()

    @contextmanager
    def button(self, name, aiming=False):
        self.mouse_guard(aiming)
        release = True
        try:
            try:
                self.api.mouse(name, False)
            except OSError:
                release = False  # SendInput inserted zero events
                raise
            yield
        finally:
            if release:
                try:
                    self.api.mouse(name, True)
                except OSError:
                    self.api.mouse(name, True)
                    raise

    def perform(self, command, args):
        spec = gesture(command, args)
        if "move" in spec:
            self.mouse_guard()
            self.api.mouse("move", False, *spec["move"])
            self.check()
            return
        with self.button(spec["button"]):
            if "during" not in spec:
                self.wait(spec["ms"])
                return
            self.wait(spec["ms"] - 2 * TAP_MS)
            if spec["during"] == "click":
                with self.button("left", aiming=True):
                    self.wait(TAP_MS)
            else:
                self.mouse_guard(aiming=True)
                self.sequence([(spec["during"], TAP_MS)])
            self.wait(TAP_MS)

    def sequence(self, steps):
        try:
            for i, (key, ms) in enumerate(steps):
                if i:
                    self.wait(67)
                self.hold(key, ms)
        finally:
            self.key_up()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--pid", type=int)
    parser.add_argument("command", choices=["tap", "hold", "sequence", "rank-tap", *MOUSE_COMMANDS])
    parser.add_argument("steps", nargs="+", help="KEY, KEY MS, KEY[:MS] ..., rank-tap ALT or CTRL, BUTTON [MS], DX DY, or [KEY] AIM_MS")
    args = parser.parse_args(argv)
    log = ROOT / "build/evidence/phase43255/game-input"
    for folder in (log.parents[2], log.parents[1], log.parent, log):
        folder.mkdir(exist_ok=True)
        if folder.resolve() != folder:
            raise RuntimeError("Redirected log directory")
    with (log / (uuid.uuid4().hex + ".jsonl")).open("x", encoding="utf8") as stream:
        def record(status, **data):
            line = json.dumps(dict(time=time.time(), status=status, **data))
            print(line, file=stream, flush=True)
            print(line, flush=True)

        try:
            mouse = args.command in MOUSE_COMMANDS
            rank = args.command == "rank-tap"
            if (mouse or rank) and not args.dry_run and (not args.pid or args.pid < 1):
                raise ValueError("Mouse and rank commands require --pid from the runner")
            steps = (gesture if mouse else plan)(args.command, args.steps)
            record("plan", command=args.command, steps=steps, dry=args.dry_run, pid=args.pid)
            if args.dry_run:
                record("dry-run", scans=[] if mouse else [PACKET_SCANS[k] for k, _ in steps])
                return 0
            if sys.platform != "win32":
                raise RuntimeError("Windows required")
            api = Windows()
            controller = Controller(api, args.pid)
            identity = controller.identity
            record("target", pid=identity[1], runtime=identity[2].parent.name)
            if mouse:
                controller.perform(args.command, args.steps)
            elif rank:
                controller.rank_tap(steps[0][0])
            else:
                controller.sequence(steps)
            record("released")
            return 0
        except (ValueError, RuntimeError, OSError, KeyboardInterrupt) as exc:
            record("stopped", reason=type(exc).__name__, detail=str(exc))
            return 1


if __name__ == "__main__":
    sys.exit(main())
