"""Merge base-game text resources by exact key and pack the reviewed BA2 entries."""
import codecs
import io
import re
import struct
import zlib

from tools.phase12_inputs import ba2_directory, read_exact, sha
from tools import base_menus, phase51_ui
from tools.tables import entries

UI = b"interface/translate_en.txt"
UI_SHA = "67a5e976291581f365020eb941a2545fdc751ca66f0f1014e109dac48c43aacc"
ENTRY = struct.Struct("<I4sIIQIII")
PRINTF = re.compile(rb"%%|%(?:\d+\$)?[-+#0]*\d*(?:\.\d+)?[diufsxX]")


def merge_tables(english, ukrainian):
    merged, held = {}, set()
    for kind, original in english.items():
        merged[kind] = original.copy()
        for key in original.keys() & ukrainian[kind].keys():
            source, target = original[key], ukrainian[kind][key]
            text = target.decode("utf-8")
            if "\0" in text or "\ufffd" in text or (source.strip() and not target.strip()):
                raise ValueError(f"damaged F4UA value {kind} {key:08X}")
            if PRINTF.findall(source) != PRINTF.findall(target):
                held.add((kind, key))
            else:
                merged[kind][key] = target
    return merged, held


def encode_table(kind, values):
    directory, body = bytearray(), bytearray()
    for key, value in values.items():
        directory.extend(struct.pack("<II", key, len(body)))
        if kind != ".strings":
            body.extend(struct.pack("<I", len(value) + 1))
        body.extend(value)
        body.append(0)
    result = struct.pack("<II", len(values), len(body)) + directory + body
    if dict(entries(result, kind)) != values:
        raise ValueError(f"{kind} round-trip mismatch")
    return result


def ui_lines(blob):
    if not blob.startswith(codecs.BOM_UTF16_LE):
        raise ValueError("expected UTF-16LE interface dictionary")
    lines = blob[2:].decode("utf-16le").split("\r\n")
    values = {}
    for line in lines:
        if not line:
            continue
        key, sep, value = line.partition("\t")
        if not sep or not key or ("\n" in line or "\r" in line):
            raise ValueError("malformed interface key/value line")
        if values.setdefault(key, value) != value:
            raise ValueError(f"ambiguous interface key {key!r}")
    return lines, values


def merge_ui(source, translated, additional=None):
    lines, original = ui_lines(source)
    _, targets = ui_lines(translated)
    shared = original.keys() & targets.keys()
    if additional:
        if additional.keys() - (original.keys() - targets.keys()):
            raise ValueError("supplemental caption does not identify an English-only dictionary key")
        targets = targets.copy()
        for key, text in additional.items():
            value = original[key]
            if text != text.strip() or any(c in text for c in "\0\ufffd\r\n\t"):
                raise ValueError(f"invalid supplemental caption for {key!r}")
            prefix = value[:len(value) - len(value.lstrip())]
            suffix = value[len(value.rstrip()):]
            targets[key] = prefix + text + suffix
        shared = original.keys() & targets.keys()
    for key in shared:
        a, b = original[key], targets[key]
        if (a.strip() and not b.strip()) or PRINTF.findall(a.encode()) != PRINTF.findall(b.encode()):
            raise ValueError(f"invalid format or blank interface translation for {key!r}")
    result = []
    for line in lines:
        key = line.partition("\t")[0]
        result.append(key + "\t" + targets[key] if key in shared else line)
    return codecs.BOM_UTF16_LE + "\r\n".join(result).encode("utf-16le"), {
        "shared": len(shared), "changed": sum(original[k] != targets[k] for k in shared),
        "english_only": len(original) - len(shared), "f4ua_only": len(targets) - len(shared)}


def extract(stream, item):
    _, offset, packed, size = item
    stream.seek(offset)
    data = read_exact(stream, packed or size)
    data = zlib.decompress(data) if packed else data
    if len(data) != size:
        raise ValueError("BA2 member size mismatch")
    return data


def archive_resources(stock, translated_ui, merged, *, menu_text=False, phase51_stats=None, additional_ui=None):
    names = {("strings/fallout4_en" + kind).encode(): encode_table(kind, values)
             for kind, values in merged.items()}
    names[UI] = None
    if phase51_stats is not None:
        menu_text = True
        names.update(dict.fromkeys(phase51_ui.PATHS))
    if menu_text:
        names.update(dict.fromkeys(base_menus.STOCK_SHA))
    with stock.open("rb") as stream:
        directory = list(ba2_directory(stream))
        stock_entries = [(i, row) for i, row in enumerate(directory) if row[0] in names]
        if len(stock_entries) != len(names) or {r[0] for _, r in stock_entries} != set(names):
            raise ValueError("ambiguous or missing stock resource")
        ui = extract(stream, next(row for _, row in stock_entries if row[0] == UI))
        if sha(ui) != UI_SHA:
            raise ValueError("unexpected English UI build")
        names[UI], stats = merge_ui(ui, translated_ui)
        if menu_text:
            _, values = ui_lines(names[UI])
            _, english = ui_lines(ui)
            for _, row in stock_entries:
                if phase51_stats is not None and row[0] == base_menus.MAIN:
                    names[row[0]] = phase51_ui.pause(extract(stream, row), values)
                elif row[0] in phase51_ui.PATHS:
                    names[row[0]] = phase51_ui.localize(phase51_ui.PATHS[row[0]], extract(stream, row),
                                                         english, values, phase51_stats)
                elif row[0] in base_menus.STOCK_SHA:
                    names[row[0]] = base_menus.translate_menu(row[0], extract(stream, row), values)
            stats["embedded_menu_labels"] = sum(map(len, base_menus.LABELS.values())) + len(base_menus.FORM)
            if phase51_stats is not None:
                stats["label_sources"] = phase51_ui.provenance(english, values, phase51_stats)
        if additional_ui:
            # The reviewed dictionary additions are independent of the embedded Phase 5.1 movies.
            additions = additional_ui(ui_lines(ui)[1])
            names[UI], _ = merge_ui(ui, translated_ui, additions)
            stats["supplemental_keys"] = sorted(additions)
        return pack(stream, stock_entries, names), stats


def directory_headers(stream, stock_entries):
    for index, (name, *_) in stock_entries:
        stream.seek(24 + index * ENTRY.size)
        yield name, read_exact(stream, ENTRY.size)


def pack(stream, stock_entries, names, *, renamed_stems=None, extra_headers=()):
    # Reuse Bethesda path hashes, extension, flags, sentinel and directory order.
    out_dir, body, name_table = bytearray(), bytearray(), bytearray()
    base = 24 + ENTRY.size * len(names)
    for name, header in [*directory_headers(stream, stock_entries), *extra_headers]:
        name_hash, ext, folder_hash, flags, _, _, _, sentinel = ENTRY.unpack(header)
        if renamed_stems and name in renamed_stems:
            folder, filename = name.rsplit(b"/", 1)
            stem, extension = filename.rsplit(b".", 1)
            if name_hash != (zlib.crc32(stem, 0xffffffff) ^ 0xffffffff):
                raise ValueError("Unexpected BA2 source filename hash")
            stem = renamed_stems[name]
            name_hash = zlib.crc32(stem, 0xffffffff) ^ 0xffffffff
            name = folder + b"/" + stem + b"." + extension
        data = names[name]
        # CK seeks backwards in string tables. Store every member uncompressed.
        out_dir.extend(ENTRY.pack(name_hash, ext, folder_hash, flags, base + len(body), 0, len(data), sentinel))
        body.extend(data)
        disk_name = name.replace(b"/", b"\\")
        name_table.extend(struct.pack("<H", len(disk_name)) + disk_name)
    header = struct.pack("<4sI4sIQ", b"BTDX", 1, b"GNRL", len(names), base + len(body))
    archive = header + out_dir + body + name_table
    f = io.BytesIO(archive)
    items = list(ba2_directory(f))
    if {r[0]: extract(f, r) for r in items} != names:
        raise ValueError("BA2 resource mismatch")
    return archive
