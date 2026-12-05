import os
import unittest
from pathlib import Path

from tools import phase52_terminal as terminal
from tools.base_assets import extract
from tools.phase12_inputs import ba2_directory
from tools.terminal_glyphs import CELL, REQUIRED
from tools.ui_font_audit import coverage, faces
from tools.ui_swf import movie_data, rect_end, tags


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
            self.assertTrue(all(glyphs[c][1] == CELL for c in REQUIRED))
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
