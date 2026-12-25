"""Original fixtures for module conversion, including a three-master ESP."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import phase43 as dlc, phase42 as pilot, phase423 as ww, phase4_audit as audit, poc
from tools.phase12_inputs import sha, ba2_directory, parse_tables
from test_phase42 import group, plugin, raw_tables, simple
from test_phase4_audit import archive, field, item

OWNER = audit.MODULES["workshop02"]
DEPS = (audit.BASE, pilot.OWNER)


class ConverterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.path = self.root / OWNER
        self.master = plugin(DEPS, group(b"MISC", item(0x02000001, 7), item(0x02000002, 8),
                                        item(0x01000003, 9), item(0x02000004, 10), item(0x02000005, 12)),
                             group(b"CELL", simple(b"CELL", 0x02000006, 10)),
                             group(b"ACTI", simple(b"ACTI", 0x02000007, 11, field(b"VMAD", b"opaque"))))
        self.path.write_bytes(self.master)
        stock = plugin([])
        first = plugin([audit.BASE], group(b"MISC", item(0x01000003, 9)))
        (self.root / audit.BASE).write_bytes(stock)
        (self.root / pilot.OWNER).write_bytes(first)
        base = plugin([audit.BASE], flags=0)
        (self.root / ww.BASE_ESP).write_bytes(base)
        self.en = raw_tables({i: b"Original" for i in range(7, 14)}, {7: b"Original"})
        self.ua = raw_tables({i: b"Updated" for i in range(7, 14)} | {10: b"X" * 34, 12: b"%s"}, {7: b"Other"})
        (self.root / "DLCworkshop02 - Main.ba2").write_bytes(archive(OWNER, self.en))
        source = self.root / "source.7z"
        source.write_bytes(b"fixture")
        self.audit = self.root / "audit.json"
        self.report = {"status": "audit_only_not_build_approval", "base_matches_pinned": True,
                       "f4ua_sha256": sha(b"fixture"), "masters": audit.master_graph(audit.index_data(self.root), [OWNER]),
                       "modules": {OWNER: {"english_sha256": pilot.hashes(self.en), "f4ua_sha256": pilot.hashes(self.ua)}}}
        self.audit.write_text(json.dumps(self.report))
        self.profile = [*DEPS, OWNER, ww.BASE_ESP]
        self.args = ("workshop02", self.root, source, "tar", self.audit, self.root / ww.BASE_ESP, self.profile)
        inventory = {k: (sha(self.ua[k]), len(v)) for k, v in parse_tables(self.ua).items()}
        for target in (patch.multiple(pilot, MASTER_SHA=sha(stock), PILOT_MASTER_SHA=sha(first),
                                      ARCHIVE_SHA=sha(b"fixture"), BASE_ESP_SHA=sha(base), ROOT=self.root),
                       patch.object(audit, "translated_tables", return_value=self.ua),
                       patch.object(dlc, "inventory", return_value=inventory)):
            target.start()
            self.addCleanup(target.stop)

    def test_exact_order_archive_scope_and_determinism(self):
        plan, empty = dlc.prepare(*self.args)
        self.assertIsNone(empty)
        self.assertEqual(plan["plugin_masters"], (*DEPS, OWNER))
        self.assertEqual(plan["overlaps"][0]["winner"], OWNER)
        self.assertEqual(plan["readback"]["overrides"], 2)
        self.assertEqual(plan["table_counts"]["held_ck_cell"], 1)
        self.assertEqual(plan["table_counts"]["held_format"], 1)
        with self.assertRaisesRegex(ValueError, "plan hash"):
            dlc.prepare(*self.args, approved_plan="wrong")
        digest = plan["plan_sha256"]
        _, a = dlc.prepare(*self.args, approved_plan=digest)
        _, b = dlc.prepare(*self.args, approved_plan=digest)
        self.assertEqual(a, b)
        esp = a["F4UAContraptions.esp"]
        _, meta, _ = poc.record(esp, 0, b"TES4")
        self.assertEqual([meta[v:e] for tag, _, v, e in dlc.br.fields(meta) if tag == b"MAST"],
                         [name.encode() + bytes(1) for name in (*DEPS, OWNER)])
        self.assertEqual(list(pilot.index_records(esp, (*DEPS, OWNER))), [(OWNER, 1), (OWNER, 2)])
        stream = io.BytesIO(a["F4UAContraptions - Main.ba2"])
        rows = list(ba2_directory(stream))
        self.assertEqual(len(rows), 3)
        raw = {audit.table_names(OWNER)[r[0]]: ww.assets.extract(stream, r) for r in rows}
        self.assertEqual(raw[".ilstrings"], bytes(8))
        self.assertEqual(raw[".dlstrings"], self.en[".dlstrings"])
        self.assertEqual(parse_tables(raw)[".strings"],
                         {i: (b"Original" if i in (10, 12, 13) else b"Updated") for i in range(7, 14)})
        dest = ww.save_private(plan, a, "one", "workshop02")
        self.assertTrue((dest / "plan.json").exists())
        for run in ("one", "../Data"):
            with self.assertRaises(ValueError):
                ww.save_private(plan, a, run, "workshop02")

    def test_configuration_d_conflict_and_profile_binding(self):
        control, _ = dlc.prepare(*self.args)
        blobs = {pilot.PILOT: plugin(DEPS, group(b"MISC", item(0x01000003, 9)), flags=0),
                 ww.COMPAT: plugin(DEPS, flags=0), ww.ARCHIVE: b"fixture"}
        for name, blob in blobs.items():
            (self.root / name).write_bytes(blob)
        with patch.object(dlc, "D_HASHES", pilot.hashes(blobs)):
            combined, _ = dlc.prepare(*self.args, wasteland=self.root)
            self.assertEqual(combined["candidate_order"][-3:], [pilot.PILOT, "F4UAContraptions.esp", ww.COMPAT])
            self.assertEqual(combined["overlaps"][0]["winner"], pilot.PILOT)
            with self.assertRaisesRegex(ValueError, "plan hash"):
                dlc.prepare(*self.args, wasteland=self.root, approved_plan=control["plan_sha256"])
            (self.root / ww.COMPAT).write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                dlc.prepare(*self.args, wasteland=self.root)

    def test_refuses_changed_audit_and_wrong_order(self):
        self.profile[1:3] = self.profile[1:3][::-1]
        with self.assertRaisesRegex(ValueError, "dependency"):
            dlc.prepare(*self.args)
        self.profile[1:3] = self.profile[1:3][::-1]
        self.report["modules"][OWNER]["english_sha256"][".strings"] = "wrong"
        self.audit.write_text(json.dumps(self.report))
        with self.assertRaisesRegex(ValueError, "audit"):
            dlc.prepare(*self.args)

    def test_installed_dlc_override_excluded_from_inline(self):
        other = audit.MODULES["coast"]
        (self.root / other).write_bytes(plugin([audit.BASE, OWNER], group(b"MISC", item(0x01000002, 8))))
        self.profile.insert(-1, other)
        self.report["masters"] = audit.master_graph(audit.index_data(self.root), [other])
        self.audit.write_text(json.dumps(self.report))
        plan, _ = dlc.prepare(*self.args)
        self.assertEqual(plan["readback"]["overrides"], 1)
        self.assertTrue(any(r["winner"] == other for r in plan["overlaps"]))


class InventoryTests(unittest.TestCase):
    def test_contraptions_inventory(self):
        self.assertEqual({k: v[1] for k, v in dlc.inventory(OWNER).items()},
                         {".strings": 1310, ".dlstrings": 77, ".ilstrings": 0})
