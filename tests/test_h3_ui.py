"""Synthetic ABCs for the four exact caption sites and controller display row."""
import codecs
import unittest
from unittest.mock import patch

from tools import h3_ui as ui
from tools.base_menus import abc_string, uint30
from tools.phase52_terminal import tag
from tools.ui_abc import MovieABC
from test_phase542 import fixture, records


OLD = {"$TAKE": "Взяти", "$QuickContainerTransfer": "Передати",
       "$VDSGPrepend": "Довідник", "$LEVEL": "Рівень ", "$VATS": "VATS",
       "$Other": "VANS. + VATS. %d"}
STOCK = b"\xd0\x30\x47"


def dictionary(values):
    text = "".join(f"{key}\t{value}\r\n" for key, value in values.items())
    return codecs.BOM_UTF16_LE + text.encode("utf-16le")


def movie(slots, *, control=False):
    pool = [""] * (max(slots, default=3) + 1)
    pool[1:4] = ["textField", "VATS", "PSN_A"]
    for index, key in slots.items():
        pool[index] = OLD[key]
    strings = b"".join(abc_string(s.encode()) for s in pool[1:])
    prefix = (b"\x10\0\x2e\0\1\1\1" + uint30(len(pool)) + strings +
              b"\2\x16\0\1\2\7\1\1")
    if control:
        count = ui.CONTROL_ROW + 1
        rest = (uint30(count) + bytes(4 * count) + b"\0\0\0\1" + uint30(ui.CONTROL_ROW) +
                b"\2\3\0\1" + uint30(len(STOCK)) + STOCK + b"\0\0")
        abc = MovieABC(prefix + rest)
        ui.phase52_ui.row(abc, {"$VATS": "VATS"}, ui.CONTROL_ROW, ui.sha(STOCK), "textField")
        raw = abc.data()
    else:
        raw = prefix + bytes(5)
    return fixture(tag(9, bytes(3)), tag(82, bytes(5) + raw), tag(71, b"fixture\0"))


def read_abc(blob):
    body, = (body for kind, body in records(blob) if kind == 82)
    return MovieABC(body[5:])


class H3Interface(unittest.TestCase):
    def setUp(self):
        self.members = {ui.UI: dictionary(OLD), ui.MAIN: movie({}, control=True),
                        ui.HUD: movie({1138: "$TAKE", 1142: "$QuickContainerTransfer"}),
                        ui.LOAD: movie({319: "$VDSGPrepend", 327: "$LEVEL"})}

    def test_exact_display_sites_only(self):
        original = self.members.copy()
        with patch.object(ui, "STOCK_ROW_SHA", ui.sha(STOCK)):
            report = ui.patch_ui(self.members)
        lines, values = ui.ui_lines(self.members[ui.UI])
        self.assertEqual(lines[-1], "")
        self.assertEqual(values, {"$TAKE": "ВЗЯТИ", "$QuickContainerTransfer": "ПЕРЕДАТИ",
                                  "$LEVEL": "РІВЕНЬ ", "$VDSGPrepend": "Каталог VDSG № ",
                                  "$VATS": "V.A.T.S.", "$Other": "V.A.N.S. + V.A.T.S. %d"})
        self.assertEqual(set(report["changed_keys"]), OLD.keys())
        for path in (ui.LOAD, ui.HUD, ui.MAIN):
            def extra(blob):
                return [(k, b) for k, b in records(blob) if k != 82]
            self.assertEqual(extra(original[path]), extra(self.members[path]))
            a, b = read_abc(original[path]), read_abc(self.members[path])
            if path == ui.MAIN:
                self.assertEqual(b.strings[:len(a.strings)], a.strings)
                code = next(b.bodies())[4]
                self.assertTrue(code.startswith(next(a.bodies())[4][:-1]))
                for label in ("VATS", "$VATS", "V.A.T.S."):
                    self.assertIn(b"\x2c" + uint30(b.strings.index(label)), code)
            else:
                for index, key in ui.SITES[path].items():
                    a.strings[index] = values[key]
                self.assertEqual(a.data(), b.data())

    def test_catalogue_without_numero_glyph(self):
        self.members[ui.phase542_fonts.LIB] = b"test"
        with patch.object(ui, "STOCK_ROW_SHA", ui.sha(STOCK)), patch.object(
                ui, "faces", return_value=[("Roboto Condensed", False, {})]):
            report = ui.patch_ui(self.members)
        self.assertEqual(report["numero_glyph"], {"regular": False})
        self.assertEqual(read_abc(self.members[ui.LOAD]).strings[319], "Каталог VDSG, номер ")

    def test_drift_rejected_without_mutation(self):
        for bad in ({ui.HUD: movie({1138: "$LEVEL", 1142: "$QuickContainerTransfer"})},
                    {ui.LOAD: fixture(tag(9, bytes(3)))},
                    {ui.UI: dictionary({**OLD, "$LEVEL": "%d"})},
                    {ui.UI: dictionary({"$TAKE": "Взяти"})}):
            members = {**self.members, **bad}
            with patch.object(ui, "STOCK_ROW_SHA", ui.sha(STOCK)), self.assertRaises(ValueError):
                ui.patch_ui(members)
            self.assertEqual(members, {**self.members, **bad})

    def test_unreviewed_control_row(self):
        with self.assertRaisesRegex(ValueError, "control renderer"):
            ui.patch_ui(self.members)
