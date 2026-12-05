"""Compare FO4Dump -check diagnostics by owner, field path, message and reference identity."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess

from tools.base_port import BUILD, PLUGIN
from tools.phase12 import MASTER_SHA, ROOT
from tools.phase12_inputs import file_sha

FORM = re.compile(rb"^([A-Z0-9_]{4}) - [^[]+ \[([0-9A-F]{8})\]")
REFERENCE = re.compile(rb'(not found in "?[A-Z0-9_]{4} - [^[]+ \[[0-9A-F]{8}\]).*')


def diagnostic_rows(log):
    """Yield every original diagnostic, its record, field path and comparison key."""
    ancestors = {}
    lines = log.read_bytes().split(b"\r\n")
    morph_owners = {}
    npc = None
    for index, line in enumerate(lines):
        label = line.lstrip().partition(b" -> ")[0]
        if label.startswith(b"NPC_ - ") and b" -> " in line:
            npc = FORM.match(label).groups()
        elif label == b"FMRI - Index":
            # FO4Dump prints the NPC's own missing-member diagnostic before
            # its nested morph errors and omits a closing record header.
            if npc is None:
                raise ValueError("face morph without an owning NPC")
            morph_owners[index] = npc
    for index in reversed(range(len(lines))):
        line = lines[index]
        stripped = line.lstrip(b" ")
        depth = len(line) - len(stripped)
        if stripped.startswith(b"Above errors were found in: "):
            ancestors = {d: v for d, v in ancestors.items() if d < depth}
            ancestors[depth] = stripped.partition(b": ")[2]
        elif b" -> " in stripped:
            label, _, message = stripped.partition(b" -> ")
            ancestors = {d: v for d, v in ancestors.items() if d < depth}
            ancestors[depth] = label
            path = []
            for node in [label] + [ancestors[d] for d in sorted(ancestors, reverse=True) if d < depth]:
                form = FORM.match(node)
                if form:
                    owner = morph_owners.get(index, form.groups())
                    yield index + 1, owner, tuple(reversed(path)), message, REFERENCE.sub(rb"\1", message)
                    break
                path.append(node)
            else:
                raise ValueError("diagnostic without an owning record")


def diagnostics(log):
    return Counter((owner, tuple(reversed(path)), message) for _, owner, path, _, message in diagnostic_rows(log))


def compare(directory):
    results = []
    for name in ("base-esp", "base-master"):
        progress = (directory / (name + "-progress.log")).read_bytes()
        if b"All Done." not in progress:
            raise ValueError(f"incomplete FO4Dump run for {name}")
        results.append(diagnostics(directory / (name + ".log")))
    candidate, master = results
    extra = candidate - master
    print(f"{candidate.total()} candidate diagnostics, {master.total()} baseline diagnostics, "
          f"{extra.total()} unmatched candidate diagnostics")
    if extra:
        for (form, path, message), count in extra.most_common(10):
            print(form, path, message[:160], count)
        raise ValueError("FO4Dump diagnostics differ from the master")


def run_checks(directory, data):
    directory = directory.resolve()
    stage = (ROOT / "local/xedit-data").resolve()
    if directory == stage:
        build = BUILD
    elif directory == stage / "stock-mq101":
        build = BUILD / "stock-mq101"
    else:
        raise ValueError("use local/xedit-data or local/xedit-data/stock-mq101 to stage FO4Dump inputs")
    directory.mkdir(parents=True, exist_ok=True)
    master = data / "Fallout4.esm"
    if file_sha(master) != MASTER_SHA:
        raise ValueError("unrecognized installed master")
    copy = directory / master.name
    if not copy.exists():
        shutil.copyfile(master, copy)
    if file_sha(copy) != MASTER_SHA:
        raise ValueError("unrecognized private master copy")
    stats = json.loads((build / "base-summary.json").read_text(encoding="utf-8"))
    candidate = build / PLUGIN
    if file_sha(candidate) != stats["files"][PLUGIN]["sha256"]:
        raise ValueError("candidate digest differs from build summary")
    shutil.copyfile(candidate, directory / PLUGIN)
    groups = ",".join(s for s in stats["signatures"] if s not in ("DIAL", "INFO"))
    tool = ROOT / "local/xedit-tool/xDump64.exe"
    for name, file, filters in (("base-esp", directory / PLUGIN, []),
                                ("base-master", copy, ["-dg:" + groups])):
        command = [str(tool), "-fo4", "-check", *filters, "-d:" + str(data.resolve()), str(file)]
        with (directory / (name + ".log")).open("wb") as out:
            with (directory / (name + "-progress.log")).open("wb") as progress:
                subprocess.run(command, stdout=out, stderr=progress, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--data", type=Path, help="run FO4Dump using this installed Data folder before comparing")
    args = parser.parse_args()
    if args.data:
        run_checks(args.directory, args.data)
    compare(args.directory)
