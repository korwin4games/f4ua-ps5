"""Synthetic audit tests; no game data or extracted game text is required."""
import csv
import io
from pathlib import Path
import tempfile
import unittest
import zlib

from tools import ui_coverage_audit as audit


def row(text, *, delivery="stock initial field", site="DefineEditText 7",
        resource="interface/example.swf"):
    return dict(resource=resource, rendering_site=site, reference=audit.reference(text),
                delivery=delivery, runtime_context="example", status="Unresolved", restriction="")


def fields(blob):
    return ({7: blob.decode()}, {}, [], [])


def reconcile(rows, old, new, *, english=None, ukrainian=None, scripts=None, reader=fields):
    return audit.reconcile(rows, old, new, english or {}, ukrainian or {}, view="fixture",
                           archive_sha="test", field_reader=reader, scripts=scripts)


class CoverageAuditTests(unittest.TestCase):
    def test_historical_inventory_exact(self):
        rows = audit.historical_rows()
        self.assertEqual(len(rows), 176)
        self.assertEqual(len({r["resource"] for r in rows}), 45)
        self.assertEqual(sum(r["resource"].startswith("programs/") for r in rows), 32)

    def test_initial_change_does_not_claim_retail(self):
        name = b"interface/example.swf"
        result, = reconcile([row("Sample caption")], {name: b"Sample caption"},
                            {name: "Зразок".encode()})
        self.assertEqual(result["classification"], "Localized initial text")
        self.assertEqual(result["retail_status"], "not established")
        self.assertEqual(result["source_verified"], "yes")

    def test_stock_fallback_not_unused(self):
        name = b"interface/example.swf"
        result, = reconcile([row("Item")], {name: b"Item"}, {})
        self.assertEqual(result["classification"], "Placeholder candidate")
        self.assertEqual(result["overlay_member"], "no")
        self.assertEqual(result["retail_status"], "not established")

    def test_missing_key_and_dictionary_delivery_are_distinct(self):
        self.assertEqual(audit.classify_initial("$Example", "$Example", {}, {})[0],
                         "Potential translation gap")
        self.assertEqual(audit.classify_initial("$Example", "$Example",
                                               {"$Example": "Example"}, {"$Example": "Приклад"})[0],
                         "Dictionary delivery pending")

    def test_stats_and_unknown_remain_pending(self):
        self.assertEqual(audit.classify_initial("Weight", "Weight", {}, {})[0],
                         "Renderer verification pending")
        self.assertEqual(audit.classify_initial("Unidentified sample", "Unidentified sample", {}, {})[0],
                         "Unclassified initial text")

    def test_bad_fingerprint_fails_closed(self):
        name = b"interface/example.swf"
        with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
            reconcile([row("Wrong caption")], {name: b"Actual caption"}, {})

    def test_missing_field_does_not_prove_non_use(self):
        name = b"interface/example.swf"
        def reader(blob):
            return ({7: "Item"} if blob == b"stock" else {}, {}, [], [])
        result, = reconcile([row("Item")], {name: b"stock"}, {name: b"final"}, reader=reader)
        self.assertEqual(result["classification"], "Field identity review")

    def test_runtime_expression_verified_by_method_and_line(self):
        name = b"interface/example.swf"
        expression = 'label.htmlText = "<b>" + value + "</b>";'
        record = row(expression, delivery="runtime display", site="Label.as#update@2")
        with tempfile.TemporaryDirectory() as root:
            scripts = Path(root)
            path = scripts / "example.swf/scripts/Label.as"
            path.parent.mkdir(parents=True)
            path.write_text("function update():void {\n" + expression + "\n}\n", encoding="utf-8")
            result, = reconcile([record], {name: b"stock"}, {}, scripts=scripts)
            self.assertEqual(result["source_verified"], "yes")
            self.assertEqual(result["classification"], "Runtime verification pending")
            self.assertIn("markup", result["evidence"])
            path.write_text("function different():void {\n" + expression + "\n}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "method mismatch"):
                reconcile([record], {name: b"stock"}, {}, scripts=scripts)

    def test_final_runtime_comparison_ignores_changed_line_numbers(self):
        expression = 'label.text = "Synthetic";'
        record = row(expression, delivery="runtime display", site="Label.as#update@2")
        with tempfile.TemporaryDirectory() as root:
            scripts = Path(root)
            path = scripts / "example.swf/scripts/Label.as"
            path.parent.mkdir(parents=True)
            path.write_text("function update():void {\n\n" + expression + "\n}\n", encoding="utf-8")
            self.assertEqual(audit.runtime_comparison(record, expression, scripts),
                             "stock expression present")
            path.write_text("function update():void {\nlabel.text = value;\n}\n", encoding="utf-8")
            self.assertEqual(audit.runtime_comparison(record, expression, scripts),
                             "stock expression not found - review")
            path.write_text("function other():void {\n" + expression + "\n}\n", encoding="utf-8")
            self.assertEqual(audit.runtime_comparison(record, expression, scripts),
                             "final method missing - review")

    def test_runtime_without_scripts_is_not_verified(self):
        name = b"interface/example.swf"
        record = row("synthetic expression", delivery="runtime display", site="Label.as#update@2")
        result, = reconcile([record], {name: b"stock"}, {})
        self.assertEqual(result["source_verified"], "not checked")
        self.assertEqual(result["classification"], "Runtime verification pending")

    def test_gfx_decode_padding_and_truncation(self):
        data = b"fixture"
        header = b"CFX\x09" + (len(data)+8).to_bytes(4, "little")
        self.assertEqual(audit.read_gfx(header + zlib.compress(data + b"padding")),
                         b"FWS" + header[3:] + data)
        with self.assertRaisesRegex(ValueError, "truncated"):
            audit.read_gfx(header + zlib.compress(b"x"))

    def test_public_csv_omits_private_text_and_keeps_site(self):
        name = b"interface/example.swf"
        original = "Private synthetic\r\ncaption"
        results = reconcile([row(original)], {name: original.encode()}, {name: "Зразок".encode()})
        public = audit.csv_bytes(results)
        self.assertNotIn(b"Private synthetic", public)
        self.assertNotIn("Зразок".encode(), public)
        parsed, = csv.DictReader(io.StringIO(audit.csv_bytes(results, private=True).decode(), newline=""))
        self.assertEqual(parsed["original_or_expression"], original)
        self.assertEqual(parsed["final_initial_text"], "Зразок")


if __name__ == "__main__":
    unittest.main()
