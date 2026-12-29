"""Optional private, client-only BMP evidence for a verified Steam test PID."""
import argparse
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import struct
import sys
import uuid

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import game_input as keys, run_profile as rp


def bitmap(width, height, pixels):
    size = width * height * 4
    rp.require(0 < width <= 8192 and 0 < height <= 4320 and len(pixels) == size, "invalid dimensions")
    rp.require(any(len(set(pixels[channel::4])) > 1 for channel in range(3)), "blank frame")
    return struct.pack("<2sIHHI", b"BM", 54 + size, 0, 0, 54) + header(width, height) + pixels


def header(width, height):
    return struct.pack("<IiiHHIIiiII", 40, width, -height, 1, 32, 0, width * height * 4, 0, 0, 0, 0)


def capture(window):
    user = c.WinDLL("user32", use_last_error=True)
    gdi = c.WinDLL("gdi32", use_last_error=True)
    handle = w.HANDLE
    for fn, result, args in (
        (user.GetClientRect, w.BOOL, [w.HWND, c.POINTER(w.RECT)]),
        (user.PrintWindow, w.BOOL, [w.HWND, handle, w.UINT]),
        (gdi.CreateCompatibleDC, handle, [handle]),
        (gdi.CreateDIBSection, handle, [handle, c.c_void_p, w.UINT, c.POINTER(c.c_void_p), handle, w.DWORD]),
        (gdi.SelectObject, handle, [handle, handle]),
        (gdi.DeleteObject, w.BOOL, [handle]),
        (gdi.DeleteDC, w.BOOL, [handle]),
        (gdi.GdiFlush, w.BOOL, []),
    ):
        fn.restype, fn.argtypes = result, args
    rect = w.RECT()
    rp.require(user.GetClientRect(window, c.byref(rect)), "no client area")
    width, height = rect.right, rect.bottom
    rp.require(0 < width <= 8192 and 0 < height <= 4320, "invalid client size")
    dc = gdi.CreateCompatibleDC(None)
    rp.require(dc, "no memory DC")
    image = old = None
    try:
        data = c.c_void_p()
        info = c.create_string_buffer(header(width, height))
        image = gdi.CreateDIBSection(dc, info, 0, c.byref(data), None, 0)
        rp.require(image and data.value, "no bitmap")
        old = gdi.SelectObject(dc, image)
        rp.require(old, "bitmap selection failed")
        c.memset(data, 0, width * height * 4)
        rp.require(user.PrintWindow(window, dc, 1) and gdi.GdiFlush(), "client capture failed")
        return bitmap(width, height, c.string_at(data, width * height * 4))
    finally:
        if old:
            gdi.SelectObject(dc, old)
        if image:
            gdi.DeleteObject(image)
        gdi.DeleteDC(dc)


def save(api, pid, label):
    rp.require(re.fullmatch("[A-Za-z0-9_-]{1,48}", label), "invalid evidence label")
    build = rp.directory(keys.ROOT, "build")
    state = rp.directory(build, "profile-state")
    pending = rp.child(state, "pending.json")
    raw = rp.regular(pending).read_bytes()
    record = json.loads(raw)
    tx = record["backup"]
    rp.require(re.fullmatch("[0-9a-f]{32}", tx) and record["version"] == 3, "unexpected transaction")
    backup = rp.directory(state, tx)
    rp.require(rp.regular(rp.child(backup, "inventory.json")).read_bytes() == raw, "inventory mismatch")
    before = keys.target(api, pid)
    rp.require(before[2].parent.name == record["runtime"], "wrong runtime")
    frame = capture(before[0])
    stamp = datetime.now(timezone.utc)
    rp.require(keys.target(api, pid) == before and rp.regular(pending).read_bytes() == raw,
               "focus or transaction changed")
    folder = build
    for name in ("evidence", "phase43253", "frames", tx):
        folder = rp.directory(folder, name, True)
    filename = f"{stamp:%Y%m%dT%H%M%S%fZ}-{pid}-{label}-{uuid.uuid4().hex}.bmp"
    path = rp.child(folder, filename)
    with path.open("xb") as stream:
        stream.write(frame)
    rp.require(rp.current(path) == rp.sha(frame), "frame verification failed")
    print(rp.sha(frame), path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", required=True, type=int)
    parser.add_argument("label")
    args = parser.parse_args()
    if os.name != "nt" or args.pid <= 0:
        parser.error("requires Windows and a verified game PID")
    save(keys.Windows(), args.pid, args.label)
