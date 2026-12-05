import io
import os
from pathlib import Path
import struct
import unittest

from tools import base_menus, phase51_ui, terminal_glyphs
from tools.base_assets import UI, extract, ui_lines
from tools.base_port import ARCHIVE, PHASE51_ARCHIVE_SHA, PLUGIN, ROOT, generate
from tools.phase12_inputs import ba2_directory, sha
from tools.ui_abc import MovieABC
from tools.ui_font_audit import coverage, faces
from tools.ui_swf import movie_data, rect_end, tags


def movie_tags(blob):
    data = movie_data(blob)
    return list(tags(data, rect_end(data, 0) + 4))


def get_abc(tag):
    return MovieABC(tag[tag.index(0, 4) + 1:])


def members(stream):
    return {row[0]: extract(stream, row) for row in list(ba2_directory(stream))}


class DisplayTests(unittest.TestCase):
    def test_supplement_contains_only_required_original_outlines(self):
        font = terminal_glyphs.font_tag()
        data = bytes.fromhex("080000010100") + font + b"\0\0"
        blob = b"FWS\x0a" + struct.pack("<I", 8+len(data)) + data
        (name, bold, glyphs), = faces(blob)
        self.assertEqual(name, terminal_glyphs.FACE)
        self.assertFalse(bold)
        self.assertEqual(set(glyphs), set("ҐґЄєІіЇїʼ"))
        self.assertEqual(len({outline for outline, _ in glyphs.values()}), 9)
        self.assertTrue(all(len(outline) > 20 and advance == 11059 for outline, advance in glyphs.values()))
        self.assertEqual([t for t, _, _ in tags(font)], [75, 56])

    def test_coverage_detects_shared_boxes_and_missing_codepoints(self):
        g = {chr(n): (b"missing box", 1) for n in range(1024, 1040)}
        g["Ґ"] = g["Ѐ"]
        g["А"] = (b"letter A", 1)
        result = coverage(g)
        self.assertIn("Ґ", result["empty_or_box"])
        self.assertIn("ʼ", result["absent"])
        self.assertNotIn("А", result["empty_or_box"] + result["absent"])

    def test_unreviewed_movie_and_conflicting_engine_labels_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "unreviewed"):
            phase51_ui.localize("terminalmenu", b"other build", {}, {}, {})
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            phase51_ui.lookup_labels(("$a", "$b"), {"$a":"A", "$b":"A"}, {"$a":"one", "$b":"two"})


@unittest.skipUnless(os.environ.get("F4UA_DATA"), "set F4UA_DATA for the installed interface comparison")
class InstalledDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = Path(os.environ["F4UA_DATA"])
        archive = Path(os.environ.get("F4UA_ARCHIVE", ROOT.parent / "F4UA.7z"))
        cls.files, _, summary = generate(data, archive, os.environ.get("F4UA_TAR", "tar"), phase51=True)
        cls.summary = summary["interface"]
        cls.updated = members(io.BytesIO(cls.files[ARCHIVE]))
        with (data / "Fallout4 - Interface.ba2").open("rb") as stream:
            names = set(cls.updated) | {b"interface/fonts_en.swf"}
            rows = [r for r in ba2_directory(stream) if r[0] in names]
            cls.stock = {r[0]: extract(stream, r) for r in rows}
        cls.values = ui_lines(cls.updated[UI])[1]

    def test_gate_plugin_and_base_translations_have_the_previous_hashes(self):
        self.assertEqual(sha(self.files[PLUGIN]), "b0519160522c69cc55d783ee009b281324c763a02056bb753689e9f6b0cfac79")
        self.assertEqual(len(self.updated), 14)
        self.assertEqual(sha(self.files[ARCHIVE]), PHASE51_ARCHIVE_SHA)
        self.assertEqual(self.updated[base_menus.SPECIAL], base_menus.translate_menu(
            base_menus.SPECIAL, self.stock[base_menus.SPECIAL], self.values))
        digest = {name.decode(): sha(blob) for name, blob in self.updated.items() if not name.endswith(b".swf")}
        self.assertEqual(digest, LEGACY_TEXT_HASHES)
        self.assertEqual(self.summary["engine_stat_labels"], 86)
        font = self.summary["fonts"]
        self.assertEqual(font["stock_config"]["terminal_face"], "Share-TechMono Regular")
        self.assertEqual(font["f4ua_config"]["terminal_face"], "Share-TechMono")

    def test_scaleform_methods_and_nontext_assets_against_stock(self):
        allowed = {"terminalmenu": {13, 332}, "pipboy_datapage": {554}, "pipboy_invpage": {639, 922}}
        for path, stem in phase51_ui.PATHS.items():
            with self.subTest(stem=stem):
                original = movie_tags(self.stock[path])
                updated = movie_tags(self.updated[path])
                if stem == "terminalmenu":
                    extra = [raw for t, _, raw in updated if t in (75, 56)]
                    self.assertEqual(b"".join(extra), terminal_glyphs.font_tag())
                    updated = [row for row in updated if row[0] not in (75, 56)]
                self.assertEqual([r[0] for r in original], [r[0] for r in updated])
                changed_fields = set()
                for (kind, before, _), (_, after, _) in zip(original, updated):
                    if kind == 82:
                        a, b = get_abc(before), get_abc(after)
                        old = {i: (l,c,e) for i,_,_,l,c,e in a.bodies()}
                        new = {i: (l,c,e) for i,_,_,l,c,e in b.bodies()}
                        added = {a.layout()[1][0]} if stem in ("terminalmenu", "pipboy_datapage") else set()
                        self.assertEqual(new.keys(), old.keys() | added)
                        self.assertEqual({i for i in old if old[i] != new[i]}, allowed.get(stem, set()))
                        self.assertEqual(a.names, b.names[:len(a.names)])
                        for key in phase51_ui.KEYS.get(stem, "").split("|"):
                            if key:
                                self.assertEqual(b.strings[a.strings.index(key)], self.values[key])
                        for i, label in enumerate(a.strings):
                            if label.startswith(("PSN_", "Xenon_")) or label in ("$dmg", "$dr"):
                                self.assertEqual(b.strings[i], label)
                        for prefix in phase51_ui.PREFIXES.get(stem, ()):
                            key, suffix = prefix[1:].split(" ", 1)
                            self.assertEqual(b.strings[a.strings.index(prefix)], self.values[key]+" "+suffix)
                    elif kind == 37 and before != after:
                        field = int.from_bytes(before[:2], "little")
                        self.assertEqual(before[:-1].rpartition(b"\0")[0], after[:-1].rpartition(b"\0")[0])
                        changed_fields.add(field)
                    else:
                        self.assertEqual(before, after)
                fields = set(phase51_ui.TEXT.get(stem, {})) | set(phase51_ui.INITIAL.get(stem, {}))
                self.assertEqual(changed_fields, fields)

    def test_pause_and_perk_labels_fit_stock_fields(self):
        font = {n: g for n, _, g in faces(self.stock[b"interface/fonts_en.swf"])}
        pause = base_menus.MAIN
        old = movie_tags(self.stock[pause])
        new = movie_tags(self.updated[pause])
        changes = [(k,b,v) for (k,b,_), (t,v,_) in zip(old,new) if b != v]
        self.assertEqual({k for k,_,_ in changes}, {37,82})
        self.assertEqual(len(changes), 2)
        for k,b,v in changes:
            if k == 37:
                self.assertEqual(b[:rect_end(b,2)], v[:rect_end(v,2)])
                self.assertEqual(v[:2], b"\x1d\0")
                self.assertIn(b'$MAIN_Font\0@\1', v)
                self.assertIn(b'size="16"', v)
            else:
                self.assertEqual(get_abc(b).rest, get_abc(v).rest)
        for key in base_menus.LABELS[pause]:
            label = self.values["$INSTALLED" if key == "$INSTALLED CONTENT" else key]
            width = sum(font["Roboto Condensed"][ch][1] * 16/20480 + .1 for ch in label)
            self.assertLessEqual(width, 121)  # 125 px field minus both gutters
        for attribute in phase51_ui.SPECIAL:
            label = self.values["$" + attribute]
            width = sum(font["Roboto Condensed Bold"][ch][1] * 26/20480 for ch in label)
            self.assertLess(width, 216)  # centered 220 px field


LEGACY_TEXT_HASHES = {
    "interface/translate_en.txt": "8dab73637d89165f6afc3fe13ae665dd8fdeeb4f16a53b719c2b3e50d8982475",
    "strings/fallout4_en.dlstrings": "a1112cf33869f3539c82b9762df98edacd4f7fc61e29e468d96e49af3b8d15ea",
    "strings/fallout4_en.ilstrings": "56f91f8c7047a4720110c714867afd1d8e5f679c4b3fee316cc1ed298c399ba4",
    "strings/fallout4_en.strings": "55773344ca478c5a89a4415335e772923772724c44eef291e33c14068f7ec26f",
}
