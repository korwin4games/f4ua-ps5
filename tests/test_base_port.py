import io
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools.base_assets import encode_table, merge_tables, merge_ui
from tools.base_plugin import Source, build_plugin, verify_overrides
from tools.base_port import ARCHIVE, PLAYSTATION_ARCHIVE, PLUGIN, PREVIOUS_SHA, ROOT, generate, install
from tools.phase12 import write_atomic
from tools.base_records import editor_texts, fields, inline_fields, localized, records
from tools.base_xedit import diagnostics
from tools.phase12_inputs import ba2_directory, sha
from tools.poc import HEADER, pack_field
from tools.tables import entries


def ui(*lines):
    return b"\xff\xfe" + "\r\n".join(lines).encode("utf-16le")


class BasePortTests(unittest.TestCase):
    def test_editor_corrections_respect_field_context_and_stock_whitespace(self):
        def record(sig, parts):
            raw = b"".join(pack_field(tag, struct.pack("<I", key)) for tag, key in parts)
            return HEADER.pack(sig, len(raw), bytes(16)) + raw

        en = {".strings": {1: b"name", 2: b"join ", 3: b"prefix", 4: b"cell"},
              ".dlstrings": {5: b"body", 6: b"description"}}
        book = "one – two\u200b".encode()
        ua = {".strings": {1: b"new  ", 2: b"other ", 3: b"part ", 4: b"place "},
              ".dlstrings": {5: book, 6: book}}
        master = (record(b"NPC_", [(b"FULL", 1), (b"SHRT", 1)]) +
                  record(b"MISC", [(b"FULL", 2)]) + record(b"INNR", [(b"WNAM", 3)]) +
                  record(b"CELL", [(b"FULL", 4)]) + record(b"BOOK", [(b"DESC", 5)]) +
                  record(b"PERK", [(b"DESC", 6)]))
        result, changes = editor_texts(master, en, ua)
        self.assertEqual(changes, {(".strings", 1): "display-name", (".dlstrings", 5): "book-text"})
        self.assertEqual(result[".strings"], {**ua[".strings"], 1: b"new"})
        self.assertEqual(result[".dlstrings"], {5: b"one - two", 6: book})
        self.assertEqual(ua[".strings"][1], b"new  ")
        with self.assertRaisesRegex(ValueError, "conflicting uses"):
            editor_texts(master + record(b"INNR", [(b"WNAM", 1)]), en, ua)

    def test_fo4dump_compares_the_owner_and_reference_of_each_diagnostic(self):
        def log(adjacent, label):
            lines = [b"    NPC_ - Actor [00000009] -> Missing required members",
                     b"          FMRI - Index -> <Face morph index 12345678 not found in RACE - Race [00000021] " + label,
                     b"        Above errors were found in: Face Morph",
                     b"      Above errors were found in: Face Morphs",
                     b"    NPC_ - Actor [" + adjacent + b"] -> Missing required members",
                     b'  Above errors were found in: GRUP Top "NPC_"',
                     b"        FormID -> [01000001] <Error: Could not be resolved>",
                     b"      Above errors were found in: Property #0",
                     b"    Above errors were found in: QUST - Quest [00000007] " + label]
            return b"\r\n".join(lines)

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "check.log"
            p.write_bytes(log(b"00000008", b"first name"))
            first = diagnostics(p)
            p.write_bytes(log(b"00000006", b"second name"))
            second = diagnostics(p)
            for (owner, path, message), count in first.items():
                if path:
                    self.assertEqual(second[(owner, path, message)], count)
                    self.assertEqual(owner[1], b"00000009" if path[0] == b"FMRI - Index" else b"00000007")
            p.write_bytes(log(b"00000008", b"first name").replace(b"[01000001]", b"[02000001]"))
            self.assertEqual((first - diagnostics(p)).total(), 1)

    def test_context_sensitive_fields(self):
        key = struct.pack("<I", 9)
        for sig, parts, expected in [
            (b"QUST", [(b"QOBJ", b"\x01\0"), (b"NNAM", key), (b"ANAM", key), (b"NNAM", b"tail\0")], [b"NNAM"]),
            (b"PERK", [(b"EPFT", b"\x07"), (b"EPFD", key), (b"PRKF", b""), (b"EPFD", key)], [b"EPFD"]),
            (b"GMST", [(b"EDID", b"sLabel\0"), (b"DATA", key)], [b"DATA"]),
            (b"GMST", [(b"EDID", b"iCount\0"), (b"DATA", key)], []),
        ]:
            raw = b"".join(pack_field(t, v) for t, v in parts)
            with self.subTest(sig=sig, parts=parts):
                self.assertEqual([s[0] for s in localized(sig, raw)], expected)

    def test_text_fallback_and_extended_field(self):
        en = {".strings": {1: b"abc", 2: b"none", 3: b"Uses %s"}}
        ua = {".strings": {1: b"x" * 65536, 3: b"replacement", 4: b"extra"}}
        texts, held = merge_tables(en, ua)
        self.assertEqual(held, {(".strings", 3)})
        for kind in (".strings", ".ilstrings", ".dlstrings"):
            self.assertEqual(dict(entries(encode_table(kind, texts[".strings"]), kind)), {
                1: ua[".strings"][1], 2: b"none", 3: b"Uses %s"})
        raw = pack_field(b"FULL", struct.pack("<I", 1)) + pack_field(b"DATA", b"\x01\x02")
        after = inline_fields(raw, localized(b"MISC", raw), texts)
        self.assertTrue(after.startswith(b"XXXX"))
        self.assertEqual([(tag, after[v:e]) for tag, _, v, e in fields(after)],
                         [(b"FULL", ua[".strings"][1] + b"\0"), (b"DATA", b"\x01\x02")])
        with self.assertRaises(ValueError):
            localized(b"MISC", pack_field(b"FULL", b"bad"))

    def test_ui_merge_preserves_original_keys_duplicates_and_layout(self):
        stock = ui("$A\told", "$A\told", "", "$B\tstay")
        ua = ui("$A\tnew", "$C\tsurplus")
        result, stats = merge_ui(stock, ua)
        self.assertEqual(result, ui("$A\tnew", "$A\tnew", "", "$B\tstay"))
        self.assertEqual(stats, dict(shared=1, changed=1, english_only=1, f4ua_only=1))
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            merge_ui(ui("$A\tfirst", "$A\tsecond"), ua)

    def test_source_and_sibling_order_and_preservation(self):
        group = struct.pack("<4sIII", b"MISC", 0, 7, 0)
        detail = struct.pack("<IIIHH", 0, 42, 0, 131, 0)
        raw = pack_field(b"FULL", struct.pack("<I", 1)) + pack_field(b"DATA", b"gameplay")
        rec = HEADER.pack(b"MISC", len(raw), detail) + raw
        master = HEADER.pack(b"GRUP", 24 + len(rec), group) + rec
        en, ua = {".strings": {1: b"before"}}, {".strings": {1: b"after"}}
        plugin, mapping, stats = build_plugin(master, en, ua, ua, set())
        self.assertIn(b"0000002A,FULL,0,0,strings,00000001,f4ua,inline+archive", mapping)
        self.assertEqual(stats["unrelated_fields_verified"], 1)
        path, sig, header, s, e = next(records(master, 0, len(master)))
        expected = {42: Source(sig, header, path, s, e)}
        with self.assertRaisesRegex(ValueError, "unrelated"):
            verify_overrides(plugin.replace(b"gameplay", b"modified"), master, expected, ua, 2)
        with self.assertRaisesRegex(ValueError, "inline text"):
            verify_overrides(plugin.replace(b"after", b"wrong"), master, expected, ua, 2)

    def test_staging_idempotence_and_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            files = {PLUGIN: b"esp", ARCHIVE: b"ba2"}
            (data / ARCHIVE).write_bytes(b"existing")
            with self.assertRaisesRegex(ValueError, "Different file"):
                install(files, data)
            self.assertFalse((data / PLUGIN).exists())
            (data / ARCHIVE).unlink()
            (data / PLAYSTATION_ARCHIVE).write_bytes(b"existing PlayStation build")
            with self.assertRaisesRegex(ValueError, "Different file"):
                install(files, data)
            self.assertFalse((data / PLUGIN).exists())
            self.assertFalse((data / ARCHIVE).exists())
            (data / PLAYSTATION_ARCHIVE).unlink()
            install(files, data)
            install(files, data)
            self.assertEqual({p.name: p.read_bytes() for p in data.iterdir()},
                             {**files, PLAYSTATION_ARCHIVE: files[ARCHIVE]})

    def test_known_upgrade_rolls_back_on_locked_archive_and_can_retry(self):
        old = {PLUGIN: b"old esp", ARCHIVE: b"old ba2", PLAYSTATION_ARCHIVE: b"old ba2"}
        new = {PLUGIN: b"new esp", ARCHIVE: b"new ba2"}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(PREVIOUS_SHA, {n: sha(b) for n, b in old.items()}):
            data = Path(tmp)
            for name, value in old.items():
                (data / name).write_bytes(value)

            def locked(path, value):
                if path.name == PLAYSTATION_ARCHIVE:
                    raise PermissionError("archive in use")
                write_atomic(path, value)

            with patch("tools.base_port.write_atomic", side_effect=locked), self.assertRaises(PermissionError):
                install(new, data)
            self.assertEqual({p.name: p.read_bytes() for p in data.iterdir()}, old)
            install(new, data)
            self.assertEqual({p.name: p.read_bytes() for p in data.iterdir()},
                             {**new, PLAYSTATION_ARCHIVE: new[ARCHIVE]})

    def test_quest_with_master_relative_script_keeps_its_translated_children(self):
        def record(sig, form, parts):
            header = struct.pack("<IIIHH", 0, form, 0, 131, 0)
            return HEADER.pack(sig, len(parts), header) + parts

        def group(label, kind, data):
            detail = struct.pack("<4sIII", label, kind, 0, 0)
            return HEADER.pack(b"GRUP", 24 + len(data), detail) + data

        quest = record(b"QUST", 0x5E63E, pack_field(b"VMAD", b"keep-in-master"))
        topic = record(b"DIAL", 41, b"")
        response = record(b"INFO", 42, pack_field(b"NAM1", struct.pack("<I", 11)))
        info_group = group(struct.pack("<I", 41), 7, response)
        quest_group = group(struct.pack("<I", 0x5E63E), 10, topic + info_group)
        master = group(b"QUST", 0, quest + quest_group)
        en, ua = {".ilstrings": {11: b"before"}}, {".ilstrings": {11: b"after"}}
        plugin, _, stats = build_plugin(master, en, ua, ua, set())
        self.assertEqual(stats["signatures"], {"DIAL": 1, "INFO": 1})
        self.assertNotIn(b"keep-in-master", plugin)
        self.assertIn(b"after\0", plugin)


@unittest.skipUnless(os.environ.get("F4UA_DATA"), "set F4UA_DATA for base-game build verification")
class InstalledBasePortTests(unittest.TestCase):
    def test_full_candidate_golden_build(self):
        files, mapping, stats = generate(Path(os.environ["F4UA_DATA"]),
                                        Path(os.environ.get("F4UA_ARCHIVE", ROOT.parent / "F4UA.7z")),
                                        os.environ.get("F4UA_TAR", "tar"))
        self.assertEqual(sha(files[PLUGIN]), "120a285ef986dc290269a26880fdd121f31605c8e78ccac5a4fd0df980b84612")
        self.assertEqual(sha(files[ARCHIVE]), "6f3b3b28058181b73e95d5f6e6fe046ada7101a77af25aa0709c97c05d0ed1d8")
        archive = io.BytesIO(files[ARCHIVE])
        members = list(ba2_directory(archive))
        self.assertEqual(len(members), 4)
        for name, offset, packed_size, size in members:
            self.assertEqual(packed_size, 0, name)
            if name.startswith(b"strings/"):
                archive.seek(offset)
                count, payload_size = struct.unpack("<II", archive.read(8))
                self.assertEqual(size, 8 + count * 8 + payload_size)
                for index in (count - 1, 0):
                    archive.seek(offset + 8 + index * 8)
                    key, position = struct.unpack("<II", archive.read(8))
                    self.assertGreater(key, 0)
                    self.assertLess(position, payload_size)
        self.assertEqual(stats["editor_corrections"], {"display-name": 2312, "book-text": 8})
        self.assertEqual(stats["overrides"], 118628)
        self.assertEqual(stats["unrelated_fields_verified"], 1254675)
        self.assertEqual(stats["changed_in_package"], 120796)
        self.assertEqual(stats["interface"]["changed"], 790)
        self.assertIn(b"00036CB7,english,archive-unmapped", mapping)
