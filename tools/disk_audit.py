"""Read-only file allocation inventory. Never follow reparse points."""
from collections import Counter
import os
from pathlib import Path
import shutil
import stat


if os.name == "nt":
    import ctypes as ct
    from ctypes import wintypes as wt

    class Standard(ct.Structure):
        _fields_ = [("allocated", ct.c_int64), ("length", ct.c_int64),
                    ("links", wt.DWORD), ("pending", ct.c_ubyte), ("directory", ct.c_ubyte)]

    class Identity(ct.Structure):
        _fields_ = [("volume", ct.c_uint64), ("file_id", ct.c_ubyte * 16)]

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    open_file = kernel.CreateFileW
    open_file.argtypes = (wt.LPCWSTR, wt.DWORD, wt.DWORD, wt.LPVOID, wt.DWORD, wt.DWORD, wt.HANDLE)
    open_file.restype = wt.HANDLE
    get_info = kernel.GetFileInformationByHandleEx
    get_info.argtypes = (wt.HANDLE, ct.c_int, wt.LPVOID, wt.DWORD)
    get_info.restype = wt.BOOL
    close = kernel.CloseHandle
    close.argtypes = (wt.HANDLE,)
    close.restype = wt.BOOL


def metadata(path, info):
    if os.name != "nt":
        if not info.st_ino:
            raise ValueError("missing inode")
        return (info.st_dev, info.st_ino), (info.st_size, info.st_blocks * 512, info.st_nlink)
    # Read attributes only, share read/write/delete, OPEN_EXISTING, OPEN_REPARSE_POINT.
    handle = open_file(str(path), 0x80, 7, None, 3, 0x00200000, None)
    if handle == wt.HANDLE(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        standard, identity = Standard(), Identity()
        for kind, data in ((1, standard), (18, identity)):
            if not get_info(handle, kind, ct.byref(data), ct.sizeof(data)):
                raise ct.WinError(ct.get_last_error())
        if standard.pending or standard.directory or not any(identity.file_id):
            raise ValueError("unstable file identity")
        return (identity.volume, bytes(identity.file_id)), (standard.length, standard.allocated, standard.links)
    finally:
        close(handle)


def totals(counts, files):
    unique = exclusive = logical = 0
    for key, seen in counts.items():
        length, allocated, links = files[key]
        logical += length * seen
        unique += allocated
        if seen == links:
            exclusive += allocated
    return dict(entries=sum(counts.values()), ids=len(counts), logical=logical, unique=unique,
                shared=unique - exclusive, exclusive=exclusive)


def scan(root):
    root = Path(root).absolute()
    files, rows, errors = {}, [], []
    skipped = 0

    def link(info):
        return stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT

    def visit(folder):
        nonlocal skipped
        counts = Counter()
        try:
            for path in folder.iterdir():
                try:
                    info = path.lstat()
                    if link(info):
                        skipped += 1
                    elif stat.S_ISDIR(info.st_mode):
                        if os.path.ismount(path):
                            skipped += 1
                        else:
                            counts.update(visit(path))
                    elif stat.S_ISREG(info.st_mode):
                        key, values = metadata(path, info)
                        if files.setdefault(key, values) != values:
                            raise ValueError("file changed during scan")
                        counts[key] += 1
                    else:
                        skipped += 1
                except (OSError, ValueError) as exc:
                    errors.append(f"{path}: {exc}")
        except OSError as exc:
            errors.append(f"{folder}: {exc}")
        rows.append((folder.relative_to(root), totals(counts, files)))
        return counts

    if link(root.lstat()) or not root.is_dir():
        raise ValueError("select a real directory")
    counts = visit(root)
    if any(n > files[k][2] for k, n in counts.items()):
        errors.append("link count changed during scan")
    return rows, skipped, errors


def report(root):
    root = Path(root).absolute()
    rows, skipped, errors = scan(root)
    summary = rows[-1][1]
    print(f"Audit: {root}")
    print("MiB (nested rows overlap, do not sum)")
    print("     Logical       Unique       Shared    Exclusive  Directory")
    for folder, row in sorted(rows, key=lambda item: (-item[1]["logical"], str(item[0]))):
        if folder == Path(".") or row["logical"] >= 100 * 1024**2:
            print(" ".join(f"{row[k] / 1024**2:12.2f}" for k in
                           ("logical", "unique", "shared", "exclusive")), folder)
    print("Project totals:", " ".join(f"{k}={v}" for k, v in summary.items()), "(sizes in bytes)")
    print(f"Skipped links/mounts/special: {skipped}, errors: {len(errors)}")
    print(f"Volume free: {shutil.disk_usage(root).free / 1024**3:.2f} GiB")
    if errors:
        for message in errors[:10]:
            print(message)
        raise ValueError("partial audit, do not rely on exclusive size")
