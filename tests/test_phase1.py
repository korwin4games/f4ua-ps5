"""All records, names and sentences in these fixtures are synthetic."""
import struct
import unittest
import zlib

from tools import poc, tables


def table(kind, rows):
    directory = bytearray()
    payload = bytearray()
    for key, value in rows:
        directory.extend(struct.pack("<II", key, len(payload)))
        value += b"\0"
        if kind != ".strings":
            payload.extend(struct.pack("<I", len(value)))
        payload.extend(value)
    return struct.pack("<II", len(rows), len(payload)) + directory + payload


class TableTests(unittest.TestCase):
    def test_ukrainian_alphabet(self):
        alphabet = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
        phrase = alphabet + alphabet.upper() + " п’ять — об'єкт №1"
        for kind in tables.KINDS:
            data = table(kind, [(17, phrase.encode("utf-8")), (2, b"")])
            rows = dict(tables.entries(data, kind))
            self.assertEqual(rows[17].decode("utf-8"), phrase)
            self.assertEqual(rows[2], b"")

    def test_table_failures(self):
        for kind in tables.KINDS:
            normal = table(kind, [(4, b"abc")])
            malformed = [normal[:-1], normal[:-1] + b"x",
                         table(kind, [(4, b"a"), (4, b"b")]),
                         normal[:12] + b"\xff" * 4 + normal[16:]]
            if kind != ".strings":
                malformed.append(normal[:16] + b"\xff" * 4 + normal[20:])
            for data in malformed:
                with self.subTest(kind=kind, data=data), self.assertRaises(ValueError):
                    list(tables.entries(data, kind))

    def test_translation_integrity(self):
        source = {10: "Dear <Alias=Friend>, take %d."}
        good = {10: "Любий друже <Alias=Friend>, візьми %d."}
        tables.compare(source, good)
        for bad in [{9: good[10]}, {}, {10: ""}, {10: good[10] + "\ufffd"},
                    {10: good[10].replace("%d", "%s")}, {10: "Друже, візьми %d."}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tables.compare(source, bad)


def field(tag, value):
    return struct.pack("<4sH", tag, len(value)) + value


def fixture(compressed=False, master=b"Fallout4.esm\0", form=10, flags=0, full=poc.MARKER):
    meta = field(b"MAST", master)
    header = struct.pack("<4sIII8x", b"TES4", len(meta), flags, 0) + meta
    item = field(b"EDID", b"BobbyPin\0") + field(b"FULL", full) + field(b"DATA", bytes(range(8)))
    if compressed:
        item = struct.pack("<I", len(item)) + zlib.compress(item)
    child = struct.pack("<4sIII8x", b"MISC", len(item), 0x40000 if compressed else 0, form) + item
    return header + struct.pack("<4sI4s12x", b"GRUP", 24 + len(child), b"MISC") + child


class ProbeTests(unittest.TestCase):
    def test_exact_binary_delta(self):
        label = "Шпилька Ґґ Єє Іі Її п’ять".encode("utf-8") + b"\0"
        for compressed in (True, False):
            self.assertEqual(poc.build(fixture(compressed)), fixture(compressed, full=label))

    def test_refuse_unexpected_templates(self):
        for bad in [fixture(master=b"Example.esm\0"), fixture(form=11), fixture(flags=0x80),
                    fixture() + b"extra", fixture()[:-1], fixture(full=b"unexpected\0")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                poc.build(bad)
