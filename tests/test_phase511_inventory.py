import json
from pathlib import Path
import tempfile
import unittest

from tools.base_xedit import diagnostics
from tools.phase511_inventory import ck_rows, dump_rows, resource_rows, strict_table_rows
from tools.phase511_localization import token_status
from tools.phase511_summary import summarize


class InventoryTests(unittest.TestCase):
    def test_resource_warnings_preserve_unexpected_occurrences(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report = {}
            known = "WARNING: SWF tried to import assets from external SWF"
            for run, messages in (("phase51", [known]), ("phase511", [known, "ERROR: malformed tag"])):
                (root / run).mkdir()
                (root / run / "jpexs.log").write_text("\n".join(messages), encoding="utf8")
                report[run] = {"warnings": messages}
            path = root / "resource-report.json"
            path.write_text(json.dumps(report), encoding="utf8")
            rows = list(resource_rows(path))
            self.assertEqual([r["status"] for r in rows], ["tool limitation", "tool limitation", "unresolved"])
            summary = {r["category"]: r for r in summarize(rows, [])}
            self.assertEqual(summary["resource diagnostic"]["new"], 1)
            self.assertEqual(summary["external SWF import"]["summary_or_info"], 1)
            log = root / "strict.log"
            log.write_text("ValueError: changed token sequence at 0x5fa", encoding="utf8")
            entry = {"code": 1, "log": str(log), "message": log.read_text(encoding="utf8")}
            path.write_text(json.dumps({"phase511/.dlstrings": entry}), encoding="utf8")
            self.assertEqual(list(strict_table_rows(path))[0]["status"], "unresolved")

    def test_ck_preserves_duplicate_summary_continuations_and_logger_notices(self):
        header = b"CELLS:\t<CURRENT>\t\tCELL 'Example' (00000042)\tErrors were encountered during InitItem for interior cell:\r\n"
        body = b"\r\nCell 'Example' (00000042)\r\n\r\nCheck Warnings for details.\r\n"
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "gui.log"
            file.write_bytes(b"DEFAULT: We have lost some logs! reinjecting... lost: 1\r\n" + (header + body) * 2)
            rows = list(ck_rows(file))
            self.assertEqual([r["tagged"] for r in rows], [False, True, True])
            self.assertEqual(rows[1]["diagnostic"], rows[2]["diagnostic"])
            self.assertNotEqual(rows[1]["raw_offset"], rows[2]["raw_offset"])
            self.assertEqual(rows[1]["form_id"], "00000042")
            self.assertTrue(rows[1]["current"])
            self.assertIn("Check Warnings for details.", rows[1]["diagnostic"])

    def test_vmad_and_alias_context_with_original_message(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "dump.log"
            file.write_bytes(
                b"        FormID -> [00000077] <Error: Could not be resolved>\r\n"
                b"      Above errors were found in: Property #24\r\n"
                b'        Alias -> <Warning: Quest Alias not found in "QUST - Quest [00000042] <Example>">\r\n'
                b"      Above errors were found in: Property #15\r\n"
                b"    Above errors were found in: VMAD - Virtual Machine Adapter\r\n"
                b"  Above errors were found in: QUST - Quest [00000042] <Example>\r\n")
            rows = sorted(dump_rows(file), key=lambda r: r["raw_line"])
            self.assertEqual([r["category"] for r in rows], ["unresolved FormID", "quest alias"])
            self.assertEqual(rows[0]["field"], "VMAD - Virtual Machine Adapter/Property #24/FormID")
            self.assertEqual(rows[1]["field"], "VMAD - Virtual Machine Adapter/Property #15/Alias")
            self.assertIn("00000077", rows[0]["diagnostic"])
            self.assertEqual(diagnostics(file).total(), len(rows))

    def test_literal_percent_and_named_dynamic_values(self):
        self.assertEqual(token_status("12% faster", "На 12% швидше", "На 12% швидше")[0], "scanner false positive")
        self.assertEqual(token_status("<Alias=A> <Alias=B>", "", "<Alias=B> <Alias=A>")[0], "named tokens reordered")
        self.assertEqual(token_status("<Alias=A> <Alias=B>", "", "<Alias=A>")[0], "unresolved dynamic text")
