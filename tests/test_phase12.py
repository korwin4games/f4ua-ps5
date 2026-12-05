"""Synthetic localized records by default. Real-file checks use F4UA_DATA and the archive."""
import csv
import os
from pathlib import Path
import struct
import unittest

from tools import phase12 as cli
from tools import phase12_records as esp
from tools.phase12_inputs import coverage, id_gaps, sha
from tools.poc import pack_field
from tools.tables import KINDS


def fixture():
    en = {kind: {} for kind in KINDS}
    ua = {kind: {} for kind in KINDS}
    records = {}
    for form, target in esp.TARGETS.items():
        parts = [(b"EDID", target.edid.encode() + b"\0")] if target.edid else []
        for tag, keys in target.ids.items():
            for index, key in enumerate(keys):
                if (target.sig, tag) == (b"QUST", b"NNAM"):
                    parts.append((b"QOBJ", struct.pack("<H", 10 + index)))
                if (target.sig, tag) == (b"QUST", b"CNAM"):
                    parts.extend([(b"INDX", struct.pack("<HH", 10 + index, 0)), (b"QSDT", b"\0")])
                if (target.sig, tag) == (b"INFO", b"NAM1"):
                    parts.append((b"TRDA", bytes(4) + b"\1" + bytes(15)))
                if key:
                    for kind in KINDS:
                        en[kind][key] = f"Original {kind} {key}".encode()
                        ua[kind][key] = f"Зразок {kind} {key}".encode()
                parts.append((tag, struct.pack("<I", key)))
        # A non-text payload whose numerical value is also a reviewed StringID.
        parts.append((b"DATA", struct.pack("<II", 0x1DB6B, form)))
        groups = tuple(label + bytes(8) for label in esp.group_path(target.sig))
        records[form] = esp.Record(groups, struct.pack("<IIIHH", 0, form, 17, 131, 0), parts)
    return records, en, ua


class ExtendedTests(unittest.TestCase):
    def setUp(self):
        self.records, self.en, self.ua = fixture()
        self.mapping = {form: esp.resolve(form, record.parts, self.en, self.ua)
                        for form, record in self.records.items()}
        self.plugin = esp.build(self.records, self.mapping)

    def test_round_trip_all_signatures_and_table_kinds(self):
        self.assertEqual(esp.verify(self.plugin, self.records, self.mapping),
                         sum(len(rec.parts) - len(self.mapping[f]) for f, rec in self.records.items()))
        _, _, records = esp.read_plugin(self.plugin, master=False)
        for form, target in esp.TARGETS.items():
            with self.subTest(signature=target.sig):
                resolved = [(t, v) for t, v in records[form].parts if t in target.ids]
                expected = []
                for tag, keys in target.ids.items():
                    kind = {b"DESC": ".dlstrings", b"CNAM": ".dlstrings", b"NAM1": ".ilstrings"}.get(tag, ".strings")
                    expected.extend((tag, self.ua[kind][key] + b"\0" if key else b"\0") for key in keys)
                self.assertEqual(resolved, expected)
                self.assertEqual(records[form].path, self.records[form].path)
        self.assertEqual(esp.build(self.records, self.mapping), self.plugin)

    def test_reject_unrelated_edit_for_each_type(self):
        for form, target in esp.TARGETS.items():
            before = pack_field(b"DATA", struct.pack("<II", 0x1DB6B, form))
            with self.subTest(signature=target.sig), self.assertRaisesRegex(ValueError, "unexpected"):
                esp.verify(self.plugin.replace(before, before[:-1] + b"x"), self.records, self.mapping)

    def test_reject_untranslated_wrong_kind_and_swapped_buttons(self):
        for form, fields in self.mapping.items():
            field = next(item for item in fields if item.key)
            other = next(kind for kind in sorted(KINDS) if kind != field.kind)
            tag = self.records[form].parts[field.index][0]
            marker = pack_field(tag, field.ukrainian + b"\0")
            for wrong in (self.ua[other][field.key], field.english):
                # Keep all container sizes valid so the field value itself must be rejected.
                wrong = wrong[:len(field.ukrainian)].ljust(len(field.ukrainian))
                with self.subTest(form=form, wrong=wrong), self.assertRaisesRegex(ValueError, "unexpected"):
                    esp.verify(self.plugin.replace(marker, pack_field(tag, wrong + b"\0")),
                               self.records, self.mapping)
        first, second = self.mapping[0x15E019][2:4]
        with self.assertRaises(ValueError):
            esp.verify(self.plugin.replace(first.ukrainian, second.ukrainian), self.records, self.mapping)

    def test_reject_damage_and_wrong_ancestry(self):
        parent = struct.pack("<II", esp.TOPIC, 7)
        form = next(iter(self.records))
        # Duplicate the intact first group or append an empty unrelated group.
        first_group = self.plugin.index(b"GRUP")
        size, = struct.unpack_from("<I", self.plugin, first_group + 4)
        duplicate = self.plugin[first_group:first_group + size]
        for bad in (self.plugin[:-1], self.plugin + self.plugin[24:],
                    self.plugin + duplicate,
                    self.plugin + struct.pack("<4sI16s", b"GRUP", 24, b"AMMO"),
                    self.plugin.replace(self.records[form].detail,
                                        struct.pack("<II", 0, 0x01000001) + self.records[form].detail[8:]),
                    self.plugin.replace(parent, struct.pack("<II", esp.QUEST, 7)),
                    self.plugin.replace(b"Fallout4.esm\0", b"Another0.esm\0"),
                    self.plugin[:8] + b"\x80" + self.plugin[9:]):
            with self.assertRaises(ValueError):
                esp.verify(bad, self.records, self.mapping)

    def test_missing_ambiguous_and_damaged_mappings(self):
        form = 10
        parts = self.records[form].parts
        field = self.mapping[form][0]
        for damaged in (parts + [parts[field.index]], parts[:field.index] + parts[field.index + 1:],
                        [(tag, bytes(4) if tag == b"FULL" else raw) for tag, raw in parts]):
            with self.assertRaises(ValueError):
                esp.resolve(form, damaged, self.en, self.ua)
        for text in (b"", b"\xff", b"%s", b"X\0Y"):
            self.ua[field.kind][field.key] = text
            with self.assertRaises(ValueError):
                esp.resolve(form, parts, self.en, self.ua)
        del self.ua[field.kind][field.key]
        with self.assertRaises(ValueError):
            esp.resolve(form, parts, self.en, self.ua)

    def test_coverage_counts_per_kind(self):
        en = {kind: {1: b"source", 2: b"", 3: b"missing", 4: b"token %s", 5: b"\xff"} for kind in KINDS}
        ua = {kind: {1: b"", 2: b"", 4: b"token", 5: b"ok", 6: b"extra"} for kind in KINDS}
        for row in coverage(en, ua):
            self.assertEqual([row[k] for k in ("english", "f4ua", "shared", "changed", "identical")], [5, 5, 4, 3, 1])
            for key in ("extra", "missing", "newly_blank", "invalid_utf8_pairs", "token_differences"):
                self.assertEqual(row[key], 1)


@unittest.skipUnless(os.environ.get("F4UA_DATA"), "set F4UA_DATA for the complete installed-file check")
class InstalledExtendedTests(unittest.TestCase):
    def test_installed_records_tables_reports_and_voice_assets(self):
        data = Path(os.environ["F4UA_DATA"])
        archive = Path(os.environ.get("F4UA_ARCHIVE", cli.ROOT.parent / "F4UA.7z"))
        records, mapping, en, ua = cli.inputs(data, archive, os.environ.get("F4UA_TAR", "tar"))
        plugin = esp.build(records, mapping)
        self.assertEqual(esp.verify(plugin, records, mapping), 329)
        self.assertEqual(sha(plugin), "f69047bd9a1ddefa9bf78dc88e92df7eca968a68177c4266e7453536be234b2e")
        cli.check_voice_assets(data / "Fallout4 - Voices.ba2")
        for name, rows in (("mapping", cli.mapping_rows(records, mapping)), ("coverage", coverage(en, ua)),
                           ("id-gaps", id_gaps(en, ua))):
            with (cli.ROOT / "reports" / f"phase12-{name}.csv").open(encoding="utf-8", newline="") as report:
                actual = list(csv.DictReader(report))
            self.assertEqual(actual, [{k: str(v) for k, v in row.items()} for row in rows])
