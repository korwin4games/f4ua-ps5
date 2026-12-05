"""Verify the shipped Papyrus evidence for each optional VMAD correction in a private temporary directory."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from tools.base_assets import extract
from tools.phase12_inputs import ba2_directory


def string_table(data):
    if data[:4] != bytes.fromhex("dec057fa"):
        raise ValueError("unexpected Fallout 4 PEX header")
    pos = 16  # magic, compiler and game versions, timestamp

    def word():
        nonlocal pos
        value, = struct.unpack_from("<H", data, pos)
        pos += 2
        return value

    def string():
        nonlocal pos
        size = word()
        value = data[pos:pos + size]
        if len(value) != size:
            raise ValueError("truncated PEX string")
        pos += size
        return value.lower()

    for _ in range(3):  # source path, user and machine
        string()
    return {string() for _ in range(word())}


def verify(game, scratch):
    manifest = Path(__file__).resolve().parents[1] / "reports/phase511-game-corrections.csv"
    with manifest.open(encoding="ascii", newline="") as stream:
        rows = list(csv.DictReader(stream))
    names = {row["property"].lower().encode() for row in rows}
    reflection = {b"getpropertyvalue", b"setpropertyvalue"}
    hits = defaultdict(set)
    assembly = {}
    contents = {}
    total = 0
    with (game / "Data/Fallout4 - Misc.ba2").open("rb") as stream:
        for entry in list(ba2_directory(stream)):
            path = entry[0].decode("ascii").lower().replace("\\", "/")
            if not path.endswith(".pex"):
                continue
            total += 1
            data = extract(stream, entry)
            for token in string_table(data) & (names | reflection):
                hits[token].add(path)
                contents[path] = data
    if any(hits[name] != {"scripts/scriptobject.pex"} for name in reflection):
        raise ValueError("unreviewed reflective script consumer")

    def disassemble(path):
        if path not in assembly:
            relative = Path(path).relative_to("scripts")
            # Keep disassemblies with homonymous basenames in distinct directories.
            work = scratch / str(len(assembly))
            dest = work / relative
            dest.parent.mkdir(parents=True)
            dest.write_bytes(contents[path])
            script = ":".join(relative.with_suffix("").parts)
            subprocess.run([game / "Papyrus Compiler/PapyrusAssembler.exe", script, "-D"],
                           cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
            assembly[path] = (work / (relative.stem + ".disassemble.pas")).read_bytes().decode("cp1252")
        return assembly[path]

    for row in rows:
        name = row["property"]
        owner = "scripts/" + row["script"].replace(":", "/").lower() + ".pex"
        if owner not in hits[name.lower().encode()] or hashlib.sha256(contents[owner]).hexdigest() != row["pex_sha256"]:
            raise ValueError(f"missing or unrecognized owner for {name}")
        source = game / "Data/Scripts/Source/Base" / Path(*row["script"].split(":")).with_suffix(".psc")
        # The approved properties are nonmandatory automatic constants. Count active source lines only.
        source_lines = [line.split(";", 1)[0].strip() for line in source.read_bytes().decode("cp1252").splitlines()]
        word = re.compile(r"\b" + re.escape(name) + r"\b", re.I)
        uses = [line for line in source_lines if word.search(line)]
        declaration = rf"{re.escape(row['type'])}\s+Property\s+{re.escape(name)}\s+Auto\s+Const"
        if len(uses) != 1 or not re.fullmatch(declaration, uses[0], re.I):
            raise ValueError(f"unreviewed source access or property flags for {name}")
        backing = re.compile(r"::" + re.escape(name) + r"_var\b", re.I)
        initial = rf"\.variable ::{re.escape(name)}_var {re.escape(row['type'])} const\s+\.userFlags [^\n]+\s+\.initialValue None\s+\.endVariable"
        if not re.search(initial, disassemble(owner), re.I):
            raise ValueError(f"missing compiled None default for {name}")
        for path in hits[name.lower().encode()]:
            code = disassemble(path)
            if path != owner and not re.search(r"^\s*\.property " + re.escape(name) + r"\s+\w+", code, re.I | re.M):
                raise ValueError(f"unexplained external use of {name} in {path}")
            for line in code.splitlines():
                op = line.strip()
                if op and not op.startswith((".", ";")) and (word.search(op) or path == owner and backing.search(op)):
                    raise ValueError(f"executable reference to {name} in {path}")
    return dict(shipped_pex_files=total, inspected_disassemblies=len(assembly), verified_bindings=len(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="Fallout 4 directory containing Data and Papyrus Compiler")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        print(json.dumps(verify(args.game.resolve(), Path(temporary)), indent=2))
