"""Synthetic-only Phase 4 audit tests; no Fallout data is needed."""
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

from tools import phase4_audit as audit, poc
from tools.phase12_inputs import sha
from tools.tables import KINDS


def field(tag, value):
    return struct.pack("<4sH", tag, len(value)) + value


def record(sig, flags, form, body):
    detail = struct.pack("<II8s", flags, form, bytes(8))
    return poc.HEADER.pack(sig, len(body), detail) + body


def master(deps=(), records=(), flags=0x81):
    header = b"".join(field(b"MAST", d.encode() + b"\0") + field(b"DATA", bytes(8)) for d in deps)
    children = b"".join(records)
    return record(b"TES4", flags, 0, header) + (
        poc.HEADER.pack(b"GRUP", 24 + len(children), b"MISC" + bytes(12)) + children if children else b"")


def item(form, key, *, flags=0, raw=None):
    body = field(b"FULL", struct.pack("<I", key)) if raw is None else raw
    if flags & 0x40000:
        body = struct.pack("<I", len(body)) + zlib.compress(body)
    return record(b"MISC", flags, form, body)


def table(kind, values):
    directory, body = bytearray(), bytearray()
    for key, value in values.items():
        directory.extend(struct.pack("<II", key, len(body)))
        if kind != ".strings":
            body.extend(struct.pack("<I", len(value) + 1))
        body.extend(value + b"\0")
    return struct.pack("<II", len(values), len(body)) + directory + body


def tables(text):
    return {kind: table(kind, {7: text} if kind == ".strings" else {}) for kind in KINDS}


def archive(owner, values, *, duplicate=False, compressed=False):
    members = [(name, values[kind]) for name, kind in sorted(audit.table_names(owner).items())]
    if duplicate:
        members.append(members[0])
    start = 24 + len(members) * 36
    entries, data, names = bytearray(), bytearray(), bytearray()
    for name, raw in members:
        blob = zlib.compress(raw) if compressed else raw
        entries.extend(struct.pack("<I4sIIQIII", 0, b"test", 0, 0, start + len(data),
                                   len(blob) if compressed else 0, len(raw), 0))
        data.extend(blob)
        names.extend(struct.pack("<H", len(name)) + name)
    return struct.pack("<4sI4sIQ", b"BTDX", 1, b"GNRL", len(members), start + len(data)) + entries + data + names


class DLCPreflightTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(audit.MODULES), 6)
        self.assertEqual(len({name for owner in audit.MODULES.values() for name in audit.table_names(owner)}), 18)

    def test_master_dependency_order_and_flags(self):
        owner = audit.MODULES["coast"]
        deps = [audit.BASE, audit.MODULES["robot"]]
        self.assertEqual(audit.dependencies(master(deps), owner), deps)
        for blob in (master(deps, flags=0x01), master(deps, flags=0x281),
                     master([audit.BASE, audit.BASE]), master([audit.BASE, "Unknown.esm"]),
                     master([audit.BASE, owner]), master([])):
            with self.subTest(blob=blob), self.assertRaises(ValueError):
                audit.dependencies(blob, owner)

    def test_missing_or_cyclic_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            a, b = audit.MODULES["robot"], audit.MODULES["coast"]
            (data / audit.BASE).write_bytes(master())
            (data / a).write_bytes(master([audit.BASE, b]))
            with self.assertRaisesRegex(ValueError, "missing required master"):
                audit.master_graph(audit.index_data(data), [a])
            (data / b).write_bytes(master([audit.BASE, a]))
            with self.assertRaisesRegex(ValueError, "cyclic"):
                audit.master_graph(audit.index_data(data), [a])

    def test_exact_archive_members_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            owner = audit.MODULES["robot"]
            name = Path(owner).stem + " - Main.ba2"
            original = tables(b"Sample")
            (data / name).write_bytes(archive(owner, original, compressed=True))
            result, origins = audit.english_tables(audit.index_data(data), owner)
            self.assertEqual(result, original)
            self.assertEqual(set(origins.values()), {name})
            with self.assertRaisesRegex(ValueError, "missing"):
                audit.english_tables(audit.index_data(data), audit.MODULES["coast"])
            (data / name).write_bytes(archive(owner, original, duplicate=True))
            with self.assertRaisesRegex(ValueError, "duplicate"):
                audit.english_tables(audit.index_data(data), owner)

    def test_mapping_with_parent_override_and_self_owned_form(self):
        owner = audit.MODULES["robot"]
        deps = [audit.BASE]
        en, ua = audit.parse_tables(tables(b"Sample")), audit.parse_tables(tables("Зразок".encode()))
        blob = master(deps, [item(9, 7), item(0x01000008, 7, flags=0x40000),
                             item(0x01000009, 8), item(0x0100000A, 7, flags=0x20),
                             item(0x0100000B, 0)])
        report = audit.scan(blob, owner, deps, en, ua)
        self.assertEqual(report["form_owners"], {audit.BASE: 1, owner: 4})
        self.assertEqual(report["counts"]["changed_fields"], 2)
        self.assertEqual(report["counts"]["deleted_records"], 1)
        self.assertEqual(report["counts"]["empty_fields"], 1)
        self.assertEqual(report["mapped_english_ids"][".strings"], 1)
        self.assertEqual(report["issues"][0]["form_owner"], owner)
        self.assertEqual(report["issues"][0]["table_owner"], owner)
        self.assertEqual(report["issues"][0]["string_id"], "00000008")

    def test_ambiguous_identity_is_fatal(self):
        owner = audit.MODULES["robot"]
        deps = [audit.BASE]
        en = audit.parse_tables(tables(b"Sample"))
        for items in ([item(0x02000001, 7)], [item(1, 7), item(1, 7)]):
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                audit.scan(master(deps, items), owner, deps, en, en)

    def test_unknown_schema_and_missing_translation_reported(self):
        owner = audit.MODULES["robot"]
        deps = [audit.BASE]
        en = audit.parse_tables(tables(b"Sample"))
        ua = {kind: {} for kind in KINDS}
        blob = master(deps, [item(1, 7), item(2, 0, raw=field(b"FULL", b"bad"))])
        report = audit.scan(blob, owner, deps, en, ua)
        self.assertEqual([i["issue"] for i in report["issues"]], ["missing_translation", "schema_error"])
        self.assertEqual(report["counts"]["schema_errors"], 1)

    def test_table_gaps_and_tokens_are_not_build_approval(self):
        en = {kind: {} for kind in KINDS}
        ua = {kind: {} for kind in KINDS}
        en[".strings"] = {7: b"%d sample", 8: b"Other"}
        ua[".strings"] = {7: b"%s sample", 9: "Інше".encode()}
        result = next(row for row in audit.table_report(en, ua) if row["kind"] == "strings")
        self.assertEqual(result["english_only_ids"], ["00000008"])
        self.assertEqual(result["f4ua_only_ids"], ["00000009"])
        self.assertEqual(result["token_differences"], 1)
        self.assertEqual(result["token_difference_ids"], ["00000007"])
        ua[".strings"][9] = b"\xff"
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            audit.table_report(en, ua)

    def test_full_audit_keeps_identical_ids_in_separate_modules_and_data_readonly(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            archive_path = data / "F4UA.7z"
            archive_path.write_bytes(b"synthetic source")
            (data / audit.BASE).write_bytes(master())
            en = tables(b"Sample")
            actual = {"robot": "Зразок".encode(), "coast": "Приклад".encode()}
            for module in actual:
                owner = audit.MODULES[module]
                (data / owner).write_bytes(master([audit.BASE], [item(0x01000001, 7)]))
                (data / (Path(owner).stem + " - Main.ba2")).write_bytes(archive(owner, en))
            before = {p.name: p.read_bytes() for p in data.iterdir()}
            by_owner = {audit.MODULES[module]: tables(text) for module, text in actual.items()}
            with patch.object(audit, "ARCHIVE_SHA", sha(archive_path.read_bytes())), \
                    patch.object(audit, "translated_tables", side_effect=lambda _, __, owner: by_owner[owner]):
                result = audit.audit(data, archive_path, "unused", tuple(actual))
            self.assertEqual(result["status"], "audit_only_not_build_approval")
            self.assertEqual(set(result["modules"]), set(by_owner))
            for name, report in result["modules"].items():
                self.assertEqual(report["mapping"]["counts"]["changed_fields"], 1)
                self.assertEqual(report["f4ua_sha256"][".strings"], sha(by_owner[name][".strings"]))
            self.assertEqual(before, {p.name: p.read_bytes() for p in data.iterdir()})
            with self.assertRaisesRegex(ValueError, "reviewed input"):
                audit.audit(data, archive_path, "unused", ("robot",))


if __name__ == "__main__":
    unittest.main()
