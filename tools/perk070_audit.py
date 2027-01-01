"""Check official file-relative rank edges. Never assume a runtime load index."""
import argparse
import json
import mmap
from pathlib import Path
import struct

from tools import base_records as br, integrated070 as c, phase4_audit as audit, phase54
from tools.phase12_inputs import file_sha
from tools.integrated070 import require

COAST, NUKA = audit.MODULES["coast"], audit.MODULES["nukaworld"]
NEXT = {
    0x00065DF5: (COAST, 0x034E7F),
    0x00065DF6: (COAST, 0x034E80),
    0x0004C921: (COAST, 0x034E81),
    0x001D246E: (COAST, 0x0365F8),
    0x001D2495: (COAST, 0x043222),
    0x001D247B: (COAST, 0x0423A4),
    0x001D2483: (COAST, 0x0423A5),
    0x001D2489: (COAST, 0x0423A3),
    0x001D244E: (NUKA, 0x029B25),
    0x000D2287: (NUKA, 0x028A22),
    0x00065E23: (NUKA, 0x028A25),
    0x001D2494: (NUKA, 0x029B26),
    0x001D2478: (NUKA, 0x0296BE),
    0x001D2488: (NUKA, 0x028A23),
    0x000207D1: (NUKA, 0x0296C0),
}


def inspect(master, owner):
    order = audit.dependencies(master, owner) + [owner]
    base_index = order.index(audit.BASE)
    local_index = order.index(owner)
    edges = {k: v for k, (source, v) in NEXT.items() if source == owner}
    found, targets = {}, set()
    for _, sig, detail, start, stop in br.records(master, 0, len(master)):
        flags, form = struct.unpack_from("<II", detail)
        index, key = form >> 24, form & 0xFFFFFF
        if index == local_index and key in edges.values():
            require(sig == b"PERK" and not flags & 32 and key not in targets, "invalid target")
            targets.add(key)
        if index != base_index or key not in c.DELEGATE:
            continue
        kind, name = c.DELEGATE[key]
        require(sig == kind and not flags & 32 and key not in found, f"invalid override {name}")
        raw = br.payload(master, detail, start, stop)
        parts = [(tag, raw[i:j]) for tag, _, i, j in br.fields(raw)]
        require([v for tag, v in parts if tag == b"EDID"] == [name.encode() + b"\0"], f"wrong EDID {name}")
        if key in edges:
            expected = struct.pack("<I", (local_index << 24) | edges[key])
            require([v for tag, v in parts if tag == b"NNAM"] == [expected], f"broken NNAM {name}")
        found[key] = {"editor": name, "source": owner, "next_local": edges.get(key),
                      "text_ids": [[tag.decode(), table, f"{sid:08X}"]
                                   for tag, _, _, _, table, sid in br.localized(sig, raw) if sid]}
    require(edges.keys() <= found.keys() and targets == set(edges.values()), "missing rank source or target")
    return found


def run(data, original, candidate):
    require(c.plugin(original.read_bytes()) == candidate.read_bytes(), "candidate ESP mismatch")
    result, hashes = {}, {}
    for owner, count in ((COAST, 26), (NUKA, 16)):
        path = data / owner
        hashes[owner] = file_sha(path)
        with path.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as master:
            rows = inspect(master, owner)
        require(len(rows) == count and not result.keys() & rows.keys(), f"unexpected overlap set {owner}")
        result.update(rows)
    require(result.keys() == c.DELEGATE.keys(), "incomplete conflict audit")
    return {"runtime": "unverified", "masters": hashes, "checked_edges": len(NEXT),
            "delegated": {f"{k:08X}": v for k, v in result.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("data", "original", "candidate"):
        parser.add_argument("--" + argument, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.data, args.original / phase54.PLUGIN, args.candidate / phase54.PLUGIN),
                     sort_keys=True, indent=2))
