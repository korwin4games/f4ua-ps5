import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import tables
from tools.base_assets import encode_table
from tools.table_syntax import LITERAL_FORMATS, check_field, fingerprint, projection


class FieldSyntaxTests(unittest.TestCase):
    def test_percent_prose_and_formatted_fields(self):
        for text in ("25% XP", "25% damage", "100% faster", "+5% for allies", "5%-8%"):
            check_field(text, "Бонус 25%")
        for spec in ("%s", "% d", "%+08.2f", "%.0f", "%3$d", "%u", "%%", "%*.*f"):
            check_field("A " + spec, "Б " + spec)
            with self.assertRaises(ValueError):
                check_field("A " + spec, "Б")
        with self.assertRaises(ValueError):
            check_field("%s/sec %dHP", "%dHP %s/sec")

    def test_scoped_literal_percentages_and_terminal_commands(self):
        for key, literals in LITERAL_FORMATS.items():
            for literal in literals:
                with self.subTest(key=key, literal=literal):
                    pair = ".strings", key
                    check_field(literal + " %s", literal + " %s", pair=pair)
                    with self.assertRaises(ValueError):
                        check_field(literal + " %s", literal, pair=pair)
                    if literal == "%rootSecurity":
                        with self.assertRaises(ValueError):
                            check_field(literal + " status", "стан", pair=pair)
        # A damaged conversion with the same spelling in a different field still fails.
        with self.assertRaises(ValueError):
            check_field("Value", "%J", pair=(".strings", 1))

    def test_malformed_tokens_and_escapes(self):
        for value in ("%q", "%2$", "%.2", "%03", "<Alias=>", "<Alias.Something=X>",
                      "<Token. Title=A>", "<Alias=X", "< Global=X>", "{actor"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                check_field("Caption", value)
        with self.assertRaises(ValueError):
            check_field(r"A\nB\tC", r"Б\nВ")
        with self.assertRaises(ValueError):
            check_field("{actor}", "{other}")

    def test_named_order_counts_and_casing(self):
        stock = "<Alias.CurrentName=One> <Global=Two> <Token.ValueInt=C> <Mag>"
        check_field(stock, "<mag> <Token.ValueInt=C> <global=Two> <Alias.CurrentName=One>")
        for bad in (stock.replace("=One", "=Two"), stock + " <mag>", stock.replace("<Mag>", ""),
                    stock.replace(".ValueInt", ".Name")):
            with self.assertRaises(ValueError):
                check_field(stock, bad)

    def test_reviewed_literal_and_formatting_are_independent_of_substitutions(self):
        src = '<p align="left"><i><soft laugh></i></p> <Alias=Reader>'
        target = "<p align='left'><i><сміється></i></p> <Alias=Reader>"
        contract = tuple(fingerprint(projection(v, delivered=True)[4]) for v in (src, target))
        check_field(src, target, contract)
        for bad in (target.replace("<сміється>", ""), target.replace("Reader", "Owner"),
                    target.replace("<i>", ""), target.replace("left", "right"),
                    target.replace("</i></p>", "</p></i>"), target + "[pagebreak]"):
            with self.assertRaises(ValueError):
                check_field(src, bad, contract)
        check_field("<font face='Fixture' size='16'> X </font>",
                    '<font size="16" face="Fixture"> Т </font>')
        for bad in ("<font size='ten'>A</font>", "<p align='left>A</p>", "<b>A",
                    "<img src='one' src='two'>", "<p unknown='test'>A</p>"):
            with self.assertRaises(ValueError):
                check_field("", bad)

    def test_legacy_decoding_requires_a_pinned_stock_table(self):
        raw = encode_table(".strings", {1: b"A\x96B", 2: "Ї".encode()})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.strings"
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                tables.read_texts(path, stock=True)
            with patch.dict("tools.phase12.ENGLISH_SHA", {".strings": hashlib.sha256(raw).hexdigest()}):
                self.assertEqual(tables.read_texts(path, stock=True), {1: "A–B", 2: "Ї"})
                with self.assertRaises(ValueError):
                    tables.read_texts(path)

    def test_exhaustive_errors_include_each_id(self):
        with self.assertRaises(ValueError) as raised:
            tables.compare({1: "%s", 2: "<Mag>"}, {1: "A", 2: "B"})
        self.assertIn("00000001", str(raised.exception))
        self.assertIn("00000002", str(raised.exception))
