"""Read the delivered records, inline fields, tables and contextual decisions independently."""
import argparse
import csv
import mmap
import os
import struct
from pathlib import Path

from tools import phase511, phase52
from tools.base_plugin import MQ101, Source, form_id, verify_overrides
from tools.base_port import ARCHIVE, BUILD, PLUGIN
from tools.base_records import fields, records
from tools.game_warning_repairs import APPROVED, repair_game_fields
from tools.phase12 import ENGLISH_SHA, MASTER_SHA, ROOT, write_atomic
from tools.phase12_inputs import ba2_directory, file_sha, sha
from tools.phase53 import ESP_A, ESP_B, MODE_A, checked, defaults, json_bytes
from tools.phase52_coverage import walk
from tools.phase52_terminal import FACE, FIELDS, FONT_ID, LICENSE_SHA
from tools.ui_swf import movie_data, rect_end
from tools.table_syntax import LITERAL_FORMATS, fingerprint, projection
from tools.tables import compare, entries


def terminal_readback(stock, delivered):
    def blocks(movie):
        data = movie_data(movie)
        return list(walk(data[rect_end(data, 0) + 4:]))
    before, after = blocks(stock), blocks(delivered)
    if [b for k, b in before if k == 82] != [b for k, b in after if k == 82]:
        raise ValueError("Changed production terminal ActionScript")
    notice, = (body for kind, body in after if kind == 88)
    font_id = FONT_ID.to_bytes(2, "little")
    prefix = font_id + FACE + bytes(1)
    if not notice.startswith(prefix) or notice[-1:] != bytes(1) or sha(notice[len(prefix):-1]) != LICENSE_SHA:
        raise ValueError("Embedded terminal license differs from the pinned OFL")
    bound = []
    for kind, body in after:
        if kind == 37:
            pos = rect_end(body, 2)
            if body[pos] & 1 and body[pos+1] & 129 == 1 and body[pos+2:pos+4] == font_id:
                bound.append(int.from_bytes(body[:2], "little"))
    if sorted(bound) != sorted(FIELDS):
        raise ValueError("Incorrect set of text fields bound to the terminal font")
    return dict(production_abc_sha256=[sha(b) for k, b in after if k == 82],
                embedded_license_sha256=LICENSE_SHA, bound_field_ids=sorted(bound))


def audit(package, data, baseline):
    esp = checked(package / PLUGIN, ESP_B)
    # The master comparison expects vanilla VMAD bytes. Prove the *entire* delivered
    # ESP from the localization reference and approved edits before comparing fields.
    reference = checked(baseline / MODE_A / PLUGIN, ESP_A)
    if len(APPROVED) != 103 or repair_game_fields(reference, APPROVED) != esp:
        raise ValueError("Unified ESP differs from the 103 approved game-field edits")
    with (package / ARCHIVE).open("rb") as stream:
        archive = phase52.members(stream)
    tables = {}
    english = {}
    stock = data / "Fallout4 - Interface.ba2"
    with stock.open("rb") as f:
        directory = {r[0]: r for r in ba2_directory(f)}
        terminal = terminal_readback(phase52.extract(f, directory[phase52.TERMINAL]), archive[phase52.TERMINAL])
        for kind, expected in ENGLISH_SHA.items():
            member = ("strings/fallout4_en" + kind).encode()
            raw = phase52.extract(f, directory[member])
            if sha(raw) != expected:
                raise ValueError(f"Unknown stock {kind}")
            english[kind] = {k: phase511.stock_text(v) for k, v in entries(raw, kind)}
            tables[kind] = dict(entries(archive[member], kind))
            compare(english[kind], {k: v.decode() for k, v in tables[kind].items()}, kind=kind)

    with (ROOT / "reports/phase511-contextual-decisions.csv").open(encoding="utf-8", newline="") as f:
        reviews = list(csv.DictReader(f))
    for row in reviews:
        kind, key = row["table"], int(row["string_id"], 16)
        texts = (english[kind][key], tables[kind][key].decode())
        for delivered, text, column in zip((False, True), texts, ("source_display_sha256", "delivered_display_sha256")):
            literals = LITERAL_FORMATS.get(key, ()) if kind == ".strings" else ()
            display = projection(text, delivered=delivered, literals=literals)[4]
            if fingerprint(display) != row[column]:
                raise ValueError(f"Reviewed display differs for {kind} {key:08X}")
    with (ROOT / "reports/phase511-cell-decisions.csv").open(encoding="utf-8", newline="") as f:
        cells = list(csv.DictReader(f))
    for row in cells:
        if len(tables[".strings"][int(row["string_id"], 16)]) != int(row["bytes_after"]):
            raise ValueError(f"Reviewed CELL differs at {row['form_id']}")

    header = next(records(esp, 0, len(esp)))
    meta = esp[header[3]:header[4]]
    hedr, = (meta[i:j] for tag, _, i, j in fields(meta) if tag == b"HEDR")
    _, count, _ = struct.unpack("<fII", hedr)
    ids = {form_id(h) for path, _, h, _, _ in records(esp, 0, len(esp)) if path}
    master_path = data / "Fallout4.esm"
    if file_sha(master_path) != MASTER_SHA or MQ101 in ids:
        raise ValueError("Unexpected master or MQ101 override")
    with master_path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as master:
        source = {form_id(h): Source(sig, h, path, i, j)
                  for path, sig, h, i, j in records(master, 0, len(master)) if form_id(h) in ids}
        intact = verify_overrides(reference, master, source, tables, count)
    return dict(terminal=terminal, plugin_sha256=sha(esp), approved_game_field_edits=len(APPROVED),
                overrides_verified=len(ids), localization_reference_fields_verified=intact, contextual_decisions=len(reviews)-2,
                additional_structural_decisions=2, reviewed_cell_decisions=len(cells),
                reviewed_cells_over_33_bytes=sum(int(row["bytes_after"]) > 33 for row in cells),
                table_entries={k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--baseline", type=Path, default=Path(os.getenv("F4UA_PHASE511", defaults()[0])))
    args = parser.parse_args()
    output = BUILD / "phase53"
    report = audit(output, args.data, args.baseline)
    write_atomic(output / "field-readback.json", json_bytes(report))
    print(json_bytes(report).decode(), end="")
