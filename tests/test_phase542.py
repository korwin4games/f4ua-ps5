import io
import os
from pathlib import Path
import struct
import unittest
from xml.etree import ElementTree

from tools import phase52, phase53, phase53_fonts, phase54, phase542_probe
from tools import phase542_fonts as fonts, phase542_subtitles as subtitles
from tools.base_port import ARCHIVE
from tools.base_menus import uint30
from tools.phase12_inputs import sha
from tools.phase52_coverage import walk
from tools.phase52_terminal import tag
from tools.ui_abc import MovieABC
from tools.ui_font_audit import coverage, faces
from tools.ui_swf import movie_data, rect_end, tags


def records(movie):
    data = movie_data(movie)
    return list(walk(data[rect_end(data, 0)+4:]))


def fixture(*blocks):
    data = b"\x08\0\0\x1e\x01\0" + b"".join(blocks) + tag(1, b"") + tag(0, b"")
    return b"FWS\x0a" + struct.pack("<I", len(data)+8) + data


def symbols(body):
    count, = struct.unpack_from("<H", body)
    result = {}
    pos = 2
    for _ in range(count):
        ident, = struct.unpack_from("<H", body, pos)
        end = body.index(0, pos+2)
        result[ident] = body[pos+2:end]
        pos = end+1
    if pos != len(body) or len(result) != count:
        raise ValueError("Invalid asset linkage")
    return result


class FontBinding(unittest.TestCase):
    def test_local_perk_binding_preserves_controller_and_shape_records(self):
        def field(ident, alias):
            return struct.pack("<H", ident) + b"\x08\0\x04\x81" + alias + b"\0\x40\x01\0"
        title = field(1, b"$BRODY")
        prompt = field(2, b"$Controller_Buttons")
        lock = struct.pack("<H", 3) + b"shape"
        movie = fixture(tag(9, bytes(3)), tag(37, title), tag(37, prompt), tag(2, lock))
        definitions = {(75, 7): b"outlines", (88, 7): b"notice"}
        bound = records(fonts.bind_movie(b"test", movie, aliases={b"$BRODY": 7}, embedded_fonts=definitions))
        local_id = struct.pack("<H", 65007)
        self.assertIn((37, title[:4] + b"\x05\x01" + local_id + b"\x40\x01\0"), bound)
        self.assertIn((75, local_id + b"outlines"), bound)
        self.assertIn((88, local_id + b"notice"), bound)
        self.assertIn((37, prompt), bound)
        self.assertIn((2, lock), bound)

    def test_primary_page_labels_double_without_resizing_subheadings(self):
        family = b"$MAIN_Font_Bold\0"
        def field(ident, label, height):
            return (struct.pack("<H", ident) + b"\x08\0\x84\x81" + family +
                    struct.pack("<H", height) + b"\0" + label.encode() + b"\0")
        names = ("ПАРАМЕТРИ", "ПРЕД", "ІНФО", "МАПА", "РАДІО")
        unrelated = field(38, names[0], 400)
        source = [tag(37, field(i, label, 400)) for i, label in enumerate(names, 45)]
        out = fonts.uniform_pipboy_tabs(fixture(tag(37, unrelated), *source))
        expected = [field(i, label, 800) for i, label in enumerate(("ПАРАМ", *names[1:]), 45)]
        self.assertEqual([body for kind, body in records(out) if kind == 37], [unrelated, *expected])
        with self.assertRaisesRegex(ValueError, "each primary"):
            fonts.uniform_pipboy_tabs(fixture(*source[:-1]))

    def test_nested_fields_share_one_import_and_keep_layout_and_icons(self):
        def field(ident, alias):
            return tag(37, struct.pack("<H", ident) + b"\x08\0\x04\x81" + alias + b"\0\x40\x01\0")
        icon = field(3, b"$Controller_Buttons")
        regular = field(4, b"$MAIN_Font")
        bold = field(5, b"$BRODY")
        movie = fixture(tag(9, bytes(3)), icon, regular,
                        tag(39, struct.pack("<HH", 6, 1) + bold + tag(0, b"")))
        after = records(fonts.bind_movie(b"interface/example.swf", movie))
        imports, = (b for k, b in after if k == 71)
        path, table = imports.split(b"\0", 1)
        self.assertEqual((path, table[:2]), (b"f4ua_fonts.swf", b"\x01\0"))
        linked = symbols(table[2:])
        edits = [b for k, b in after if k == 37]
        self.assertEqual(edits[0], icon[6:])
        for body, source, symbol in zip(edits[1:], (regular, bold), (b"F4UARegular", b"F4UABold")):
            self.assertEqual(body[:4], source[6:10])
            self.assertEqual(body[4:6], b"\x05\x01")
            self.assertEqual(linked[int.from_bytes(body[6:8], "little")], symbol)
            self.assertEqual(body[8:], b"\x40\x01\0")
        self.assertFalse(any(k == 75 for k, _ in after))
        with self.assertRaisesRegex(ValueError, "collides"):
            fonts.bind_movie(b"test", fixture(tag(9, bytes(3)), regular, field(65008, b"$Controller_Buttons")))

    def test_subtitle_filter_preserves_placement_and_rejects_ambiguous_targets(self):
        placements = [b"\x26" + struct.pack("<HH", depth, field) + b"\0" + name + b"\0"
                      for field, (depth, name) in subtitles.FIELDS.items()]
        def sprite(ident, bodies):
            return tag(39, struct.pack("<HH", ident, 1) +
                       b"".join(tag(26, b) for b in bodies) + tag(0, b""))
        result = records(subtitles.outline(fixture(sprite(100, placements), sprite(577, placements))))
        self.assertEqual([b for k, b in result if k == 26], placements)
        filtered = [b for k, b in result if k == 70]
        self.assertEqual(len(filtered), 2)
        for source, body in zip(placements, filtered):
            self.assertEqual(body[:2], b"\x26\x01")
            self.assertEqual(body[2:1+len(source)], source[1:])
            count, kind, color, blur_x, blur_y, strength, flags = struct.unpack("<BB4sIIHB", body[1+len(source):])
            self.assertEqual((count, kind, color), (1, 2, b"\0\0\0\xff"))
            self.assertEqual((blur_x / 65536, blur_y / 65536, strength / 256, flags), (2, 2, 8, 0x21))
        with self.assertRaisesRegex(ValueError, "Missing or duplicate"):
            subtitles.outline(fixture(sprite(577, placements*2)))


@unittest.skipUnless(os.getenv("F4UA_DATA") and os.getenv("F4UA_FONT_DIR"), "requires private game inputs")
class ProductionTypefaceReadback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = Path(os.environ["F4UA_DATA"])
        baseline, font = phase53.defaults()
        original = phase53.generate(data, Path(os.getenv("F4UA_PHASE511", baseline)),
                                    Path(os.getenv("F4UA_FONT_DIR", font)), os.getenv("F4UA_JAVA", "java"))
        cls.archive = original[ARCHIVE]
        cls.original_members = phase52.members(io.BytesIO(cls.archive))

    def test_pipboy_disables_shrink_only_in_primary_page_measurement(self):
        original = self.original_members[fonts.PIPBOY]
        def abc_body(movie):
            body, = (body for kind, body in records(movie) if kind == 82)
            return MovieABC(body[body.index(0, 4)+1:])
        old = abc_body(original)
        new = abc_body(fonts.uniform_pipboy_tabs(original))
        self.assertEqual(old.strings, new.strings)
        before = {i: code for i, _, _, _, code, _ in old.bodies()}
        after = {i: code for i, _, _, _, code, _ in new.bodies()}
        self.assertEqual({i for i in before if before[i] != after[i]}, {605})
        shrink = b"\x66" + uint30(old.qname("TEXTAUTOSZ_SHRINK"))
        fixed = b"\x66" + uint30(new.qname("TEXTAUTOSZ_NONE"))
        self.assertEqual(before[605].count(shrink), 1)
        self.assertEqual(after[605], before[605].replace(shrink, fixed))

    def test_pc_book_faces_and_perk_labels_use_local_outlines(self):
        data = Path(os.environ["F4UA_DATA"])
        general = phase54.shared_interface(self.archive, data)
        before = phase52.members(io.BytesIO(general))
        pc = phase52.members(io.BytesIO(fonts.pc_documents_and_perks(general)))
        panels = {b"interface/examinemenu.swf": {161: 7, 162: 7},
                  b"interface/workshop.swf": {88: 7, 91: 7}}
        book_faces = {"$HandwrittenFont": "Handwritten_Institute", "$Papier_font": "B_52",
                      "$MAIN_Font": "Roboto Condensed", "$Terminal_Font": "Share-TechMono"}
        targets = {fonts.BOOK: {1: 7, 6: 9}, **panels}
        self.assertEqual(pc.keys(), before.keys())
        self.assertEqual({n for n in pc if pc[n] != before[n]}, targets.keys())
        source = {(k, int.from_bytes(b[:2], "little")): b[2:]
                  for k, b in records(pc[phase53_fonts.LIB]) if k in (75, 88)}
        for name, bindings in targets.items():
            old, new = records(before[name]), records(pc[name])
            needed = {6, 7, 8, 9, 20} if name == fonts.BOOK else {7}
            definitions = {(k, int.from_bytes(b[:2], "little") - 65000): b[2:]
                           for k, b in new if k in (75, 88)}
            self.assertEqual(definitions, {(k, i): source[k, i] for k in (75, 88) for i in needed})
            expected_faces = {("Roboto Condensed", True)}
            if name == fonts.BOOK:
                expected_faces.update((family, False) for family in book_faces.values())
            embedded = list(faces(pc[name]))
            self.assertEqual({(family, bold) for family, bold, _ in embedded}, expected_faces)
            for family, bold, glyphs in embedded:
                with self.subTest(movie=name, family=family, bold=bold):
                    self.assertEqual(coverage(glyphs), {"absent": "", "empty_or_box": ""})
                    if name in panels:
                        # Decimal ranks and punctuation are text. The lock is a separate shape.
                        marks = "0123456789:!"
                        outlines = {glyphs[c][0] for c in marks}
                        self.assertEqual(len(outlines), len(marks))
                        self.assertTrue(all(len(shape) > 2 for shape in outlines))
                        self.assertTrue(outlines.isdisjoint(glyphs[c][0] for c in (" ", "\ufffd") if c in glyphs))
                        self.assertTrue(all(glyphs[c][1] > 0 for c in marks + " "))
            changes = set()
            for (k, prev), (t, out) in zip(old, ((t, b) for t, b in new if t not in (75, 88)), strict=True):
                self.assertEqual(k, t)
                if k == 39:  # Descendants are compared individually.
                    self.assertEqual(prev[:4], out[:4])
                elif name == fonts.BOOK and k == 82:
                    def abc(body):
                        return MovieABC(body[body.index(0, 4) + 1:])
                    original, patched = abc(prev), abc(out)
                    methods = {i: c for i, _, _, _, c, _ in original.bodies()}
                    updated = {i: c for i, _, _, _, c, _ in patched.bodies()}
                    self.assertEqual({i for i in methods if methods[i] != updated[i]}, {213})
                    prefix = bytearray()
                    for alias, face in book_faces.items():
                        old_attr = uint30(patched.strings.index("face='" + alias + "'"))
                        new_attr = uint30(patched.strings.index("face='" + face + "'"))
                        builtin = "http://adobe.com/AS3/2006/builtin"
                        split = uint30(patched.qname("split", builtin, kind=8))
                        join = uint30(patched.qname("join", builtin, kind=8))
                        prefix.extend(b"\xd1\x2c" + old_attr + b"\x46" + split + b"\x01\x2c" +
                                      new_attr + b"\x46" + join + b"\x01\x85\xd5")
                    self.assertEqual(updated[213], methods[213][:2] + prefix + methods[213][2:])
                elif k == 37 and int.from_bytes(prev[:2], "little") in bindings:
                    ident = int.from_bytes(prev[:2], "little")
                    changes.add(ident)
                    p = rect_end(prev, 2)
                    rest = prev[prev.index(0, p+2)+1:]
                    self.assertEqual(out, prev[:p] + bytes((prev[p] | 1, prev[p+1] & 127)) +
                                     struct.pack("<H", 65000 + bindings[ident]) + rest)
                else:
                    self.assertEqual(prev, out)  # Includes lock placements, artwork, input hints and rank logic.
            self.assertEqual(changes, bindings.keys())

    def test_stock_special_faces_survive_the_localization(self):
        data = Path(os.environ["F4UA_DATA"])
        with (data / "Fallout4 - Interface.ba2").open("rb") as stream:
            entry, = (r for r in phase52.ba2_directory(stream) if r[0] == phase53_fonts.LIB)
            stock = phase52.extract(stream, entry)
        def native_records(movie):
            # Keep SymbolClass as well as the outlines it links to the native field aliases.
            return [(k, b) for k, b in records(movie) if k == 76 or
                    (k in (73, 75, 88) and int.from_bytes(b[:2], "little") in range(1, 6))]
        self.assertEqual(native_records(stock), native_records(self.original_members[phase53_fonts.LIB]))
        for face in ("Controller  Buttons", "Controller  Buttons inverted"):
            self.assertTrue(any(n == face and g for n, _, g in faces(stock)))

    def test_ps_fields_resolve_to_pc_outlines_and_preserve_layout(self):
        data = Path(os.environ["F4UA_DATA"])
        general = phase54.shared_interface(self.archive, data)
        pc = phase52.members(io.BytesIO(general))
        original_members = self.original_members
        pipboy = records(pc[fonts.PIPBOY])
        self.assertEqual(pc[fonts.PIPBOY], fonts.uniform_pipboy_tabs(original_members[fonts.PIPBOY]))
        bold = next(g for name, weight, g in faces(pc[phase53_fonts.LIB]) if name == "Roboto Condensed" and weight)
        tabs = [b for k, b in pipboy if k == 37 and int.from_bytes(b[:2], "little") in range(45, 50)]
        self.assertEqual(len(tabs), 5)
        for body, name in zip(tabs, ("ПАРАМ", "ПРЕД", "ІНФО", "МАПА", "РАДІО")):
            pos = rect_end(body, 2)
            self.assertTrue(body[pos+2:].startswith(b"$MAIN_Font_Bold\0" + struct.pack("<H", 800)))
            self.assertTrue(body.endswith(name.encode() + b"\0"))
            bits = "".join(f"{byte:08b}" for byte in body[2:pos])
            n = int(bits[:5], 2)
            # The five pinned fields have positive local X bounds.
            left, right = (int(bits[start:start+n], 2) for start in (5, 5+n))
            width = sum(bold[c][1] for c in name) * 40 / 20480
            self.assertLessEqual(width + 4, (right-left)/20)
        old_hud = records(original_members[subtitles.HUD])
        new_hud = records(pc[subtitles.HUD])
        placements = []
        for (kind, old), (new_kind, new) in zip(old_hud, new_hud, strict=True):
            if kind == 39:
                self.assertEqual(old[:4], new[:4])
            elif kind != new_kind:
                self.assertEqual((kind, new_kind), (26, 70))
                self.assertEqual(new, old[:1] + b"\x01" + old[1:] + subtitles.OUTLINE)
                placements.append(old.rstrip(b"\0").split(b"\0")[-1])
            elif kind == 82:
                self.assertNotEqual(new, old)  # Runtime workshop and HUD captions.
            else:
                self.assertEqual(new, old)
        self.assertEqual(len(placements), 2)
        self.assertTrue(placements[0].endswith(b"SubtitleText_tf"))
        self.assertTrue(placements[1].endswith(b"SpeakerName_tf"))

        probe = phase52.members(io.BytesIO(phase542_probe.probe(general)))
        self.assertEqual(set(probe), set(pc))
        self.assertEqual({name for name in pc if probe[name] != pc[name]},
                         {phase54.MAIN, phase53_fonts.LIB, phase53_fonts.CONFIG})
        diag_faces = {name: glyphs for name, _, glyphs in faces(probe[phase53_fonts.LIB])}
        self.assertEqual(diag_faces["F4UALibProbe"], diag_faces["Controller  Buttons"])
        self.assertIn(b'map "$F4UACfgProbe" = "Controller  Buttons" Normal', probe[phase53_fonts.CONFIG])
        self.assertNotIn(b"$F4UACfgProbe", pc[phase53_fonts.CONFIG])
        stock = data / "Fallout4 - Interface.ba2"
        archive = fonts.playstation(general, stock)
        self.assertEqual(sha(archive), phase54.PLAYSTATION_SHA)
        ps = phase52.members(io.BytesIO(archive))
        library = records(ps[fonts.LIB])
        exports, = (symbols(b) for k, b in library if k == 56)
        pc_tags = records(pc[phase53_fonts.LIB])
        for contents in (library, pc_tags):
            meta, = (b for k, b in contents if k == 77)
            license_text = ElementTree.fromstring(meta[:-1]).findtext(".//upstreamLicense")
            self.assertEqual(sha(license_text.encode()), "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4")
        for k in (75, 88):
            self.assertEqual([b for t, b in library if t == k], [
                b for t, b in pc_tags if t == k and int.from_bytes(b[:2], "little") in exports])
        families = {}
        for kind, body in library:
            if kind == 75:
                symbol = exports[int.from_bytes(body[:2], "little")]
                families[symbol] = (body[5:5+body[4]].rstrip(b"\0").decode(), bool(body[2] & 1))
        for _, _, glyphs in faces(ps[fonts.LIB]):
            self.assertFalse(any(coverage(glyphs).values()))
        config = pc[phase53_fonts.CONFIG].decode().splitlines()
        expected = {}
        for line in config:
            if line.startswith('map "'):
                _, alias, _, face, style = line.split('"')
                expected[alias.encode()] = (face, style.strip() == "Bold")
        count = movies = 0
        with stock.open("rb") as stream:
            directory = {row[0]: row for row in phase52.ba2_directory(stream)}
            for name, output in ps.items():
                if name in (fonts.LIB, phase53_fonts.CONFIG):
                    continue
                source = pc.get(name) or phase52.extract(stream, directory[name])
                if output == source:
                    continue
                self.assertTrue(name.endswith(b".swf"))
                before, after = records(source), records(output)
                imports, = (symbols(b[len(b"f4ua_fonts.swf\0\x01\0"):]) for k, b in after
                            if k == 71 and b.startswith(b"f4ua_fonts.swf\0\x01\0"))
                for old, new in zip((b for k,b in before if k == 37), (b for k,b in after if k == 37), strict=True):
                    pos = rect_end(old, 2)
                    alias, _, rest = old[pos+2:].partition(b"\0")
                    if alias.startswith(b"$Controller") or alias not in expected:
                        self.assertEqual(old, new)
                        continue
                    self.assertEqual(new[:pos], old[:pos])
                    self.assertEqual(new[pos:pos+2], bytes([old[pos] | 1, old[pos+1] & 127]))
                    self.assertEqual(new[pos+4:], rest)
                    self.assertEqual(families[imports[int.from_bytes(new[pos+2:pos+4], "little")]], expected[alias])
                    count += 1
                if name == fonts.BOOK:
                    self.assertIn(("B_52", False), [families[symbol] for symbol in imports.values()])
                    abc, = (MovieABC(b[b.index(0, 4)+1:]) for k, b in after if k == 82)
                    self.assertIn("face='B_52'", abc.strings)
                else:
                    self.assertEqual([b for k,b in before if k == 82], [b for k,b in after if k == 82])
                movies += 1
        self.assertEqual((movies, count), (45, 472))
        self.assertEqual(pc[phase52.TERMINAL], ps[phase52.TERMINAL])
        for key in pc.keys() - {phase53_fonts.LIB}:
            self.assertIn(key, ps)
