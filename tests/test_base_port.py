import io
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zlib
from collections import Counter
from unittest.mock import patch

from tools.base_assets import UI, encode_table, extract, merge_tables, merge_ui, ui_lines
from tools import base_menus
from tools.base_plugin import Source, build_plugin, verify_overrides
from tools.base_port import ARCHIVE, KNOWN_INSTALLS, PLAYSTATION_ARCHIVE, PLUGIN, ROOT, generate, install
from tools.phase12 import write_atomic
from tools.base_records import editor_texts, fields, inline_fields, localized, records
from tools.base_xedit import diagnostics
from tools.phase12_inputs import ba2_directory, sha
from tools.poc import HEADER, pack_field
from tools.tables import entries


def ui(*lines):
    return b"\xff\xfe" + "\r\n".join(lines).encode("utf-16le")


class BasePortTests(unittest.TestCase):
    def test_menu_static_text_escapes_markup_and_preserves_other_nodes(self):
        body = b"field\0<b>$Name:</b><b>$Name: suffix</b>\0"
        field = struct.pack("<H", 37 * 64 + len(body)) + body
        seen = Counter()
        label = "label & <value>" * 8
        result = base_menus.menu_tags(field, base_menus.SPECIAL, {"$Name:": label}, seen)
        self.assertEqual(seen, {"$Name:": 1})
        self.assertEqual(struct.unpack_from("<HI", result), (37 * 64 + 63, len(result) - 6))
        self.assertEqual(result[6:], body.replace(b">$Name:<", b">" + b"label &amp; &lt;value&gt;" * 8 + b"<"))
        with self.assertRaisesRegex(ValueError, "unrecognized stock menu"):
            base_menus.translate_menu(base_menus.MAIN, b"other build", {})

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
        with tempfile.TemporaryDirectory() as tmp, patch.dict(KNOWN_INSTALLS, {n: {sha(b)} for n, b in old.items()}):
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
    @classmethod
    def setUpClass(cls):
        cls.inputs = (Path(os.environ["F4UA_DATA"]), Path(os.environ.get("F4UA_ARCHIVE", ROOT.parent / "F4UA.7z")),
                      os.environ.get("F4UA_TAR", "tar"))
        cls.base = generate(*cls.inputs)

    def test_full_candidate_golden_build(self):
        files, mapping, stats = self.base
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

    def test_vault_gate_control_only_removes_mq101_overrides(self):
        files, mapping, _ = generate(*self.inputs, stock_mq101=True)
        base = self.base[0]
        self.assertEqual(files[ARCHIVE], base[ARCHIVE])
        self.assertIn(sha(files[PLUGIN]), KNOWN_INSTALLS[PLUGIN])

        def overrides(plugin):
            for path, sig, header, start, stop in records(plugin, 0, len(plugin)):
                if path:
                    yield path, sig, header, plugin[start:stop]

        control = overrides(files[PLUGIN])
        removed = []
        quest_children = struct.pack("<II", 0x1ED86, 10)
        for record in overrides(base[PLUGIN]):
            path, sig, header, _ = record
            form = int.from_bytes(header[4:8], "little")
            if (sig == b"QUST" and form == 0x1ED86) or any(g[:8] == quest_children for g in path):
                removed.append(form)
            else:
                self.assertEqual(next(control, None), record)
        self.assertIsNone(next(control, None))
        self.assertEqual(len(removed), 572)
        for form, key in ((0xCB1A1, 0x1DCF2), (0xCB1A2, 0x1B4D7), (0x2471BF, 0x357F7)):
            self.assertIn(form, removed)
            rows = [r for r in mapping.splitlines() if f",INFO,{form:08X},NAM1,".encode() in r]
            self.assertTrue(any(r.endswith(f",ilstrings,{key:08X},f4ua,archive".encode()) for r in rows))

    def test_retail_pause_menu_and_registration_keys_in_archive(self):
        data, source, tar = self.inputs

        def dictionary(stream):
            row = next(row for row in ba2_directory(stream) if row[0] == UI)
            return ui_lines(extract(stream, row))[1]

        with (data / "Fallout4 - Interface.ba2").open("rb") as stream:
            original = dictionary(stream)
        archive = dictionary(io.BytesIO(self.base[0][ARCHIVE]))
        f4ua = ui_lines(subprocess.check_output([tar, "-xOf", str(source), "Interface/Translate_en.txt"]))[1]
        for key in ("$QUICKSAVE", "$SAVE", "$LOAD", "$INSTALLED CONTENT", "$CREATION CLUB", "$HELP",
                    "$SETTINGS", "$QUIT", "$REGISTRATION FORM", "$Name:", "$POINTS AVAILABLE",
                    "$SpecialIntroText", "$RESET", "$ACCEPT"):
            with self.subTest(key=key):
                self.assertEqual(archive[key], f4ua[key])
                self.assertNotEqual(archive[key], original[key])

    def test_packaged_menu_variant_keeps_tables_and_gate_plugin(self):
        files, _, stats = generate(*self.inputs, stock_mq101=True, menu_text=True)
        self.assertEqual(sha(files[PLUGIN]), "b0519160522c69cc55d783ee009b281324c763a02056bb753689e9f6b0cfac79")
        self.assertEqual(sha(files[ARCHIVE]), "1dc619157d8f33b37592de8e5e928cf7d4b1ec2a2a06ad239da359c7ca269292")
        self.assertEqual(stats["interface"]["embedded_menu_labels"], 16)

        def members(blob):
            stream = io.BytesIO(blob)
            return {row[0]: extract(stream, row) for row in list(ba2_directory(stream))}

        updated = members(files[ARCHIVE])
        _, values = ui_lines(updated[UI])
        for name, keys in base_menus.LABELS.items():
            movie = updated.pop(name)
            contents = zlib.decompress(movie[8:])
            self.assertEqual(movie[:3], b"CWS")
            self.assertEqual(struct.unpack_from("<I", movie, 4)[0], len(contents) + 8)
            for key in keys:
                self.assertIn(base_menus.abc_string(values[key].encode()), contents)
            if name == base_menus.SPECIAL:
                for key in base_menus.FORM:
                    self.assertIn(values[key].encode(), contents)
                self.assertIn(base_menus.abc_string(values["$SpecialIntroText"].encode()), contents)
        self.assertEqual(updated, members(self.base[0][ARCHIVE]))
