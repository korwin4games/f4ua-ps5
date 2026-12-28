"""Read the delivered records, inline fields, tables and contextual decisions independently."""
import argparse
import csv
import mmap
import os
import struct
from pathlib import Path

from tools import phase511, phase52, phase53_books, phase53_book_styles, phase53_fonts, phase542_fonts
from tools.base_assets import UI, ui_lines
from tools.base_plugin import MQ101, Source, form_id, verify_overrides
from tools.base_port import ARCHIVE, BUILD, PLUGIN
from tools.base_records import fields, records
from tools.game_warning_repairs import APPROVED, repair_game_fields
from tools.phase12 import ENGLISH_SHA, MASTER_SHA, ROOT, write_atomic
from tools.phase12_inputs import ba2_directory, file_sha, sha
from tools.phase53 import BASE_BA2, BASE_ESP_A, ESP_A, ESP_B, MODE_A, checked, defaults, json_bytes
from tools.phase52_coverage import walk
from tools.phase52_terminal import FIELDS, FONT_ID
from tools.ui_font_audit import coverage, faces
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
    if notice[:2] != font_id or sha(notice[2:]) != phase53_fonts.NOTICE_SHA:
        raise ValueError("Embedded Share-TechMono attribution differs from F4UA")
    bound = []
    for kind, body in after:
        if kind == 37:
            pos = rect_end(body, 2)
            if body[pos] & 1 and body[pos+1] & 129 == 1 and body[pos+2:pos+4] == font_id:
                bound.append(int.from_bytes(body[:2], "little"))
    if sorted(bound) != sorted(FIELDS):
        raise ValueError("Incorrect set of text fields bound to the terminal font")
    return dict(production_abc_sha256=[sha(b) for k, b in after if k == 82],
                embedded_notice_sha256=phase53_fonts.NOTICE_SHA, bound_field_ids=sorted(bound))


def gallery_readback(archive, stock_library):
    original = phase53_fonts.source("Interface/fonts_en.swf", phase53_fonts.LIB_SHA)
    ps_fonts = phase542_fonts.LIB in archive
    lib = phase542_fonts.LIB if ps_fonts else phase53_fonts.LIB
    delivered = {(n, b): g for n, b, g in faces(archive[lib])}
    roles = {"Share-TechMono", "Roboto Condensed", "Handwritten_Institute", "B_52"}
    result = {}
    for name, bold, glyphs in faces(original):
        if name not in roles:
            continue
        actual = delivered[name, bold]
        if actual != {**glyphs, "ʼ": glyphs["’"]} or any(coverage(actual).values()):
            raise ValueError(f"F4UA glyph outlines or advances differ in {name} (bold={bold})")
        result[name + (" Bold" if bold else "")] = len(actual)
    if ps_fonts:
        if phase53_fonts.LIB in archive or b"interface/fonts_console.swf" in archive or len(delivered) != 5:
            raise ValueError("PS text library shadows native fonts or has extra definitions")
    else:
        for name, bold, glyphs in faces(stock_library):
            if name.startswith("Controller ") and delivered[name, bold] != glyphs:
                raise ValueError("Native controller button outlines differ")
    (name, bold, glyphs), = faces(archive[phase52.TERMINAL])
    if name != "Share-TechMono" or glyphs != delivered[name, bold]:
        raise ValueError("Terminal fields and global terminal alias use different faces")
    config = archive[phase53_fonts.CONFIG].decode().splitlines()
    expected = phase53_fonts.source("Interface/FontConfig.txt", phase53_fonts.CONFIG_SHA).decode().splitlines()
    if ps_fonts:
        expected.insert(0, phase542_fonts.FONTLIB_LINE.decode().strip())
    if [s for s in config if s.startswith(("fontlib ", "map "))] != [
            s for s in expected if s.startswith(("fontlib ", "map "))]:
        raise ValueError("One or more F4UA font assignments differ")
    dictionary = ui_lines(archive[UI])[1]
    original = ui_lines(phase53_fonts.source("Interface/Translate_en.txt",
        "628c6cb21a03e894073a7ca8d2b6edce81aa4bbd0f3847faaa859939efb49dbd"))[1]
    shared = dictionary.keys() & original.keys()
    exceptions = {k for k in shared if dictionary[k] != original[k]}
    if len(shared) != 796 or exceptions != {"$0 results found.", "$ADJUST", "$AUDIO",
            "$BNET_FirstLine_DownloadsFailed", "$CREATION CLUB NEWS", "$CREW", "$PS5_TRANSFER_PS4_SAVES", "$World"}:
        raise ValueError("Dictionary differs from the reviewed F4UA wording")
    if dictionary["$CREW"] != "КОМАНДА" or dictionary["$PS5_TRANSFER_PS4_SAVES"] != "ПЕРЕНЕСТИ З PS4":
        raise ValueError("Dictionary differs from the reviewed F4UA wording")
    return dict(typefaces=result, shared_keys=len(shared), identical_captions=len(shared)-len(exceptions),
                reviewed_exceptions=sorted(exceptions))


def audit(package, data, baseline, *, archive_name=ARCHIVE, universal=False):
    from tools.base_port import SAFE_ESP_SHA
    esp = checked(package / PLUGIN, SAFE_ESP_SHA if universal else ESP_B)
    # The master comparison expects vanilla VMAD bytes. Prove the *entire* delivered
    # ESP from the localization reference and approved edits before comparing fields.
    if file_sha(baseline / ARCHIVE) != BASE_BA2:
        raise ValueError("Unexpected baseline book descriptions")
    with (baseline / ARCHIVE).open("rb") as stream:
        phase511_books = phase52.members(stream)[phase53_books.DL]
    expected_books, book_edits = phase53_books.changes(phase511_books)
    reference = phase53_books.bind_inline(checked(baseline / MODE_A / PLUGIN, BASE_ESP_A), book_edits)
    if sha(reference) != ESP_A:
        raise ValueError("Unexpected book-only plugin changes")
    repaired = repair_game_fields(reference, APPROVED)
    if universal:
        from tools.phase4321 import strip
        if sha(repaired) != ESP_B:
            raise ValueError("Unexpected original integrated ESP")
        repaired = strip(repaired)
        reference = strip(reference)
    if len(APPROVED) != 103 or repaired != esp:
        raise ValueError("Unified ESP differs from the 103 approved game-field edits")
    with (package / archive_name).open("rb") as stream:
        archive = phase52.members(stream)
    if archive[phase53_books.DL] != expected_books or sha(expected_books) != phase53_book_styles.TABLE_SHA:
        raise ValueError("Published book descriptions differ from the reviewed print edition")
    tables = {}
    english = {}
    stock = data / "Fallout4 - Interface.ba2"
    with stock.open("rb") as f:
        directory = {r[0]: r for r in ba2_directory(f)}
        terminal = terminal_readback(phase52.extract(f, directory[phase52.TERMINAL]), archive[phase52.TERMINAL])
        gallery = gallery_readback(archive, phase52.extract(f, directory[phase53_fonts.LIB]))
        for kind, expected in ENGLISH_SHA.items():
            member = ("strings/fallout4_en" + kind).encode()
            raw = phase52.extract(f, directory[member])
            if sha(raw) != expected:
                raise ValueError(f"Unknown stock {kind}")
            english[kind] = {k: phase511.stock_text(v) for k, v in entries(raw, kind)}
            tables[kind] = dict(entries(archive[member], kind))
            styles = phase53_book_styles.contracts(english[kind]) if kind == ".dlstrings" else None
            compare(english[kind], {k: v.decode() for k, v in tables[kind].items()}, kind=kind, display_overrides=styles)

    with (ROOT / "reports/phase511-contextual-decisions.csv").open(encoding="utf-8", newline="") as f:
        reviews = list(csv.DictReader(f))
    for row in reviews:
        kind, key = row["table"], int(row["string_id"], 16)
        texts = (english[kind][key], tables[kind][key].decode())
        for delivered, text, column in zip((False, True), texts, ("source_display_sha256", "delivered_display_sha256")):
            literals = LITERAL_FORMATS.get(key, ()) if kind == ".strings" else ()
            display = projection(text, delivered=delivered, literals=literals)[4]
            expected = phase53_book_styles.STYLES.get(key, row[column]) if delivered and kind == ".dlstrings" else row[column]
            if fingerprint(display) != expected:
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
    return dict(terminal=terminal, gallery=gallery, paper_descriptions=len(book_edits),
                plugin_sha256=sha(esp), approved_game_field_edits=len(APPROVED),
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
