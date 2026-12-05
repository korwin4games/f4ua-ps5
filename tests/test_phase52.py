import os
import io
import csv
import unittest
from pathlib import Path

from tools import phase52_terminal as terminal
from tools.base_assets import extract
from tools.phase12_inputs import ba2_directory
from tools.terminal_glyphs import CELL, REQUIRED
from tools.ui_font_audit import coverage, faces
from tools.ui_swf import movie_data, rect_end, tags
from tools import phase52, phase52_credits, phase52_records, phase52_ui
from tools.tables import entries
from tools.base_assets import UI, ui_lines
from tools.base_menus import MAIN
from tools.base_port import ARCHIVE, BUILD, PLUGIN
from tools.phase12_inputs import sha
from tools.ui_abc import MovieABC, Reader
from tools.phase52_coverage import csv_bytes
from tools.phase52_coverage import contents as field_contents
from tools.phase52_verify import report_text


class ReportTests(unittest.TestCase):
    def test_coverage_preserves_embedded_carriage_returns_and_linefeeds(self):
        row = ("game", "field", "ref", "movie", "menu", "Translated", "",
               "first line\ronly CR\r\nnext", "Перший\nрядок\rдругий")
        stream = io.StringIO(csv_bytes([row], private=True).decode(), newline="")
        reader = csv.reader(stream, strict=True)
        next(reader)
        self.assertEqual(list(reader), [list(row)])

    def test_public_metadata_omits_private_text_and_legacy_punctuation_is_readable(self):
        rows = [("menu", "field 1", "text-ref", "field", "title", "Translated", "",
                 "private fixture", "власний зразок")]
        self.assertNotIn(b"private fixture", csv_bytes(rows, private=False))
        self.assertIn("власний зразок".encode(), csv_bytes(rows, private=True))
        self.assertEqual(report_text(b"a\x92b"), "a’b")


@unittest.skipUnless(os.environ.get("F4UA_FONT_DIR") and os.environ.get("F4UA_DATA"),
                     "set F4UA_FONT_DIR and F4UA_DATA for the production terminal test")
class TerminalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(os.environ["F4UA_FONT_DIR"])
        with (Path(os.environ["F4UA_DATA"]) / "Fallout4 - Interface.ba2").open("rb") as f:
            rows = {r[0]: r for r in ba2_directory(f)}
            stock_lib = extract(f, rows[b"interface/fonts_en.swf"])
            cls.stock = extract(f, rows[b"interface/terminalmenu.swf"])
        cls.font = terminal.make_font(root / "JetBrainsMono-Regular.ttf", root / "OFL.txt",
                                      stock_lib, os.environ.get("F4UA_JAVA", "java"))

    def test_single_face_coverage_geometry_and_delivery_control(self):
        def read(movie):
            data = movie_data(movie)
            return list(tags(data, rect_end(data, 0) + 4))
        original = read(self.stock)
        for diag in (False, True):
            movie = terminal.terminal(self.stock, self.font, "Спроби", diag)
            result = read(movie)
            (name, _, glyphs), = faces(movie)
            self.assertEqual(name.encode(), terminal.FACE)
            self.assertEqual(coverage(glyphs), {"absent": "", "empty_or_box": ""})
            self.assertTrue(all(glyphs[c][1] == CELL for c in REQUIRED + "№"))
            self.assertEqual(len({glyphs[c][0] for c in REQUIRED}), len(REQUIRED))
            self.assertEqual(len({glyphs[c][0] for c in REQUIRED[:33]}), 33)
            self.assertLess([k for k, _, _ in result].index(75), [k for k, _, _ in result].index(37))
            self.assertIn(b"SIL OPEN FONT LICENSE", next(b for k,b,_ in result if k==88))
            for (kind, old, _), (_, new, _) in zip(original, [t for t in result if t[0] not in (75,88)]):
                if kind == 37:
                    pos = rect_end(new, 2)
                    self.assertEqual(new[:pos], old[:pos])
                    if diag and old[:2] == b"\r\0":
                        self.assertEqual(old, new)
                    else:
                        self.assertEqual(new[pos+2:pos+4], b"\x17\0")
                        self.assertEqual(new[pos] & 1, 1)
                        self.assertEqual(new[pos+1] & 129, 1)
                elif diag and kind == 82:
                    self.assertIn(terminal.MARKER.encode(), new)
                else:
                    self.assertEqual(old, new)


@unittest.skipUnless(os.environ.get("F4UA_FONT_DIR") and os.environ.get("F4UA_DATA"),
                     "set F4UA_FONT_DIR and F4UA_DATA for the installed interface check")
class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        args = (Path(os.environ["F4UA_DATA"]), BUILD / "phase51", Path(os.environ["F4UA_FONT_DIR"]),
                os.environ.get("F4UA_JAVA", "java"))
        cls.products, cls.stock, cls.changes, cls.overlay, cls.en, cls.values = phase52.generate(*args)
        with (args[1] / ARCHIVE).open("rb") as f:
            cls.base = phase52.members(f)

    @staticmethod
    def contents(movie):
        d = movie_data(movie)
        result = list(tags(d, rect_end(d, 0) + 4))
        abc = next(MovieABC(b[b.index(0,4)+1:]) for k,b,_ in result if k==82)
        return abc, {int.from_bytes(b[:2], "little"): b for k,b,_ in result if k==37}

    def test_isolated_control_and_gate_workaround(self):
        diag = phase52.members(io.BytesIO(self.products["terminal-diagnostic/" + ARCHIVE]))
        self.assertEqual(self.overlay.keys(), diag.keys())
        self.assertEqual([k for k in diag if diag[k] != self.overlay[k]], [phase52.TERMINAL])
        self.assertEqual(sha(self.products[PLUGIN]), phase52.ESP_SHA)
        for name in self.base:
            if name.endswith((b".ilstrings", b"specialmenu.swf", b"levelupmenu.swf")):
                self.assertEqual(self.base[name], self.overlay[name])
        self.assertFalse(any(n.endswith((b".fuz", b".pex", b".esm")) for n in diag))

    def test_archive_only_record_captions_and_dynamic_placeholders(self):
        for (_, _, kind), targets in phase52_records.CAPTIONS.items():
            name = b"strings/fallout4_en." + kind.encode()
            before, after = (dict(entries(a[name], "." + kind)) for a in (self.base, self.overlay))
            self.assertEqual(before.keys(), after.keys())
            self.assertEqual({i for i in before if before[i] != after[i]}, {i for _, i in targets})
            for (_, i), text in targets.items():
                self.assertEqual(after[i].decode(), text)
        self.assertIn("%s", phase52_records.CAPTIONS["GMST", "DATA", "strings"][0x247801, 0x35A31])

    def test_delivery_probe_has_stock_fonts_and_one_changed_header_setter(self):
        control = phase52.members(io.BytesIO(self.products["terminal-delivery/" + ARCHIVE]))
        movie = control[phase52.TERMINAL]
        self.assertEqual(list(faces(movie)), [])
        old, old_fields = self.contents(self.stock[phase52.TERMINAL])
        new, fields = self.contents(movie)
        self.assertEqual(fields, old_fields)
        self.assertIn(terminal.DELIVERY_MARKER, new.strings)
        before = {i:c for i,_,_,_,c,_ in old.bodies()}
        self.assertEqual({i for i,_,_,_,c,_ in new.bodies() if before[i]!=c}, {325})

    def test_title_start_settings_guide_controls_and_dialogs(self):
        abc, fields = self.contents(self.overlay[MAIN])
        self.assertTrue(all(self.values["$Press any button to start"].encode() in fields[i] for i in (99, 137)))
        for key in ("$PS5_TRANSFER_PS4_SAVES", "$CREW", "$ADD-ONS", "$UPSELL", "$DEFAULTS", "$GAMEPLAY",
                    "$CONTROLS", "$DISPLAY", "$AUDIO", "$ON", "$OFF", "$SettingDifficultyGuideText_HC",
                    "$CONFIRM", "$ConfirmLoad", "$Delete this save?"):
            self.assertIn(self.values[key], abc.strings, key)
        self.assertEqual(self.base.keys() - self.overlay.keys(), set())
        for k in phase52_ui.OPTIONS + phase52_ui.CONTROLS:
            key = "$" + k
            self.assertIn(self.values[key], abc.strings, key)
        old = self.contents(self.base[MAIN])[0]
        before = {i:c for i,_,_,_,c,_ in old.bodies()}
        changed = {i for i,_,_,_,c,_ in abc.bodies() if before[i]!=c}
        self.assertEqual(changed, {262, 655, 659, 663, 680, 718, 729, 738})
        for key in ("$New Game Difficulty", "$Settings_FrameCap", "$Very Easy", "$Look Sensitivity",
                    "$[NEW SAVE]", "onSettingsValueChange", "OnPS5DataTransfer", "PSN_X", "SetMotd"):
            self.assertEqual(abc.strings[old.strings.index(key)], key)
        for name in ("messageboxmenu", "pipboymessagebox"):
            updated = self.contents(self.overlay[f"interface/{name}.swf".encode()])[0]
            for key in ("$SetToSurvivalConfirmMessage", "$SaveGameMissingDLCContent", "$SaveGameMissingContent"):
                self.assertIn(self.values[key], updated.strings)
            self.assertIn("onButtonPress", updated.strings)

    def test_map_and_uniform_header_geometry(self):
        p = b"interface/pipboymenu.swf"
        abc, fields = self.contents(self.overlay[p])
        prev, original = self.contents(self.base[p])
        for k in ("CurrLocationName", "Location_tf"):
            self.assertEqual(abc.strings[prev.strings.index(k)], k)
        self.assertIn("Співдружність", abc.strings)
        font = next(g for n,_,g in faces(self.stock[b"interface/fonts_en.swf"]) if n=="Roboto Condensed Bold")
        for i,key in enumerate(phase52_ui.TAB_KEYS,45):
            b = fields[i]
            self.assertEqual(b, original[i].replace(b"$MAIN_Font_Bold\0\xd0\x02", b"$MAIN_Font_Bold\0\x90\x01"))
            bits = "".join(f"{c:08b}" for c in b[2:rect_end(b,2)])
            width = int(bits[:5], 2)
            coords = [int(bits[5+j*width:5+(j+1)*width],2) for j in range(2)]
            left, right = (x - (1<<width) if x & (1<<(width-1)) else x for x in coords)
            extent = sum(font[c][1] for c in self.values[key])*20/20480
            self.assertLessEqual(extent, (right-left)/20 - 4, key)

    def test_other_ui_categories_and_preserved_phase51_runtime_lookups(self):
        for stem, captions in phase52_ui.BUTTON_CAPTIONS.items():
            key = f"interface/{stem}.swf".encode()
            old = self.contents(self.stock[key])[0].strings
            new = self.contents(self.overlay[key])[0].strings
            for source, target in captions.items():
                self.assertEqual(new[old.index(source)], target)
            for button in ("PSN_A", "PSN_Y", "PSN_L1", "Xenon_Y"):
                if button in old:
                    self.assertEqual(new[old.index(button)], button)
        for stem, key in (("workshop","$ATTACH WIRE"), ("examinemenu","$ATTACH MOD"),
                          ("bartermenu","$INVEST"), ("containermenu","$StoreAllJunk"),
                          ("looksmenu","$FACIAL HAIR"), ("loadingmenu","$LEVEL"), ("hudmenu","$TAKE")):
            name = f"interface/{stem}.swf".encode()
            a = self.contents(self.overlay[name])[0]
            self.assertIn(self.values[key], a.strings)
            for k in ("$dr", "$dmg"):
                old = self.contents(self.stock[name])[0]
                if k in old.strings:
                    self.assertEqual(a.strings[old.strings.index(k)], k)
        for stem in ("pipboy_invpage", "pipboy_datapage", "pipboy_statspage"):
            name = f"interface/{stem}.swf".encode()
            self.assertEqual(self.contents(self.overlay[name])[0].data(),self.contents(self.base[name])[0].data())
        self.assertEqual(ui_lines(self.overlay[UI])[1].keys(), self.en.keys())

    def test_credits_translate_roles_at_the_line_boundary(self):
        name = b"interface/creditsmenu.swf"
        old = self.contents(self.stock[name])[0]
        new = self.contents(self.overlay[name])[0]
        before = {i: c for i, _, _, _, c, _ in old.bodies()}
        changed = {i for i, _, _, _, c, _ in new.bodies() if c != before[i]}
        self.assertEqual(changed, {222})
        self.assertIn("ПРОВІДНИЙ ПРОГРАМІСТ", new.strings)
        self.assertNotIn(b"interface/credits.txt", self.overlay)
        data = Path(os.environ["F4UA_DATA"]) / "Fallout4 - Interface.ba2"
        with data.open("rb") as f:
            source = phase52_credits.lines(extract(f, next(r for r in ba2_directory(f)
                                                       if r[0] == b"interface/credits.txt")))
        labels = phase52_credits.headings(source)
        self.assertEqual(sum(t in labels for t in source), 685)
        code = next(c for i, _, _, _, c, _ in new.bodies() if i == 222)
        self.assertTrue(code.endswith(before[222]))
        prefix = code[:-len(before[222])]
        # Execute the generated dispatch prefix for every line, including glyphs
        # outside ASCII, trailing spaces, repeated roles and untouched attributions.
        for line in set(source):
            arg, stack, r = line, [], Reader(prefix)
            steps = 0
            while r.pos < len(prefix):
                steps += 1
                self.assertLess(steps, 85)
                op = r.byte()
                if op == 0xd1:
                    stack.append(arg)
                elif op == 0x2c:
                    stack.append(new.strings[r.u()])
                elif op == 0xd5:
                    arg = stack.pop()
                else:
                    delta = int.from_bytes(prefix[r.pos:r.pos + 3], "little", signed=True)
                    r.pos += 3
                    if op == 0x10:
                        jump = True
                    elif op == 0x12:
                        jump = not stack.pop()
                    else:
                        right, left = stack.pop(), stack.pop()
                        self.assertIn(op, (0x15, 0x1a))
                        jump = left < right if op == 0x15 else left != right
                    if jump:
                        r.pos += delta
            self.assertEqual((arg, stack, r.pos), (labels.get(line, line), [], len(prefix)))

    def test_holotape_display_traits_and_fonts_preserve_game_code(self):
        def blocks(movie):
            d = movie_data(movie)
            return [MovieABC(b[b.index(0,4)+1:]) for k,b,_ in tags(d,rect_end(d,0)+4) if k==82]
        for key, movie in self.overlay.items():
            if not key.startswith(b"programs/") and key != b"interface/remoteaccess.swf":
                continue
            for old,new in zip(blocks(self.stock[key]), blocks(movie), strict=True):
                self.assertEqual([(i,limits,c,e) for i,_,_,limits,c,e in old.bodies()],
                                 [(i,limits,c,e) for i,_,_,limits,c,e in new.bodies()])
                self.assertEqual(old.strings, new.strings[:len(old.strings)])
            for name, _, glyphs in faces(movie):
                self.assertTrue(name.startswith("F4UA Vault Mono"))
                self.assertTrue(all(ch in glyphs for ch in REQUIRED))
        for name in ("atomiccommand","grognak","redmenace","pipfall","zetainvaders"):
            strings = {s for abc in blocks(self.overlay[f"programs/{name}.swf".encode()]) for s in abc.strings}
            self.assertIn("ПОЧАТИ ГРУ", strings)
            self.assertIn("Вийти з гри?", strings)
            if name == "grognak":
                self.assertIn("Ваші знахідки: {0} і {1}!", strings)
                self.assertIn("Ви перемогли в бою!", strings)

    def test_remote_door_and_secondary_terminal_displays(self):
        for key, required in (
                (b"interface/remoteaccess.swf", ["ДВЕРІ СХОВИЩА · ВІДДАЛЕНИЙ ДОСТУП", "ГОТОВО"]),
                (b"programs/gj_defrag.swf", ["Запис…", "Читання…", "Кластер 256"]),
                (b"programs/turrethack.swf", ["Запис…", "Читання…", "(Повна оптимізація)"]),
                (b"interface/streaminginstallmenu.swf", ["Встановлення"]),
                (b"interface/sleepwaitmenu.swf", ["Поточний час", self.values["$hours."]])):
            fields = field_contents(self.overlay[key])[0]
            self.assertTrue(set(required) <= {s.strip() for s in fields.values()}, key)
            if key.endswith((b"remoteaccess.swf", b"gj_defrag.swf", b"turrethack.swf")):
                (face, _, glyphs), = faces(self.overlay[key])
                self.assertEqual(face, terminal.FACE.decode())
                self.assertTrue(all(c in glyphs for s in required for c in s if not c.isspace()))
