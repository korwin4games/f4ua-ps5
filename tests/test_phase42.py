"""Original synthetic inputs only; no Bethesda or F4UA assets in fixtures."""
from contextlib import ExitStack
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import phase42 as pilot, phase4_audit as audit, poc
from tools.phase12_inputs import sha
from tools.tables import KINDS
from test_phase4_audit import archive, field, item, record, table


def group(sig, *children, detail=None):
    body = b"".join(children)
    return poc.HEADER.pack(b"GRUP", 24 + len(body), detail or sig + bytes(12)) + body


def plugin(deps, *groups, flags=0x81):
    meta = b"".join(field(b"MAST", d.encode() + b"\0") + field(b"DATA", bytes(8)) for d in deps)
    return record(b"TES4", flags, 0, meta) + b"".join(groups)


def raw_tables(strings, dl=None, il=None):
    entries = {".strings": strings, ".dlstrings": dl or {}, ".ilstrings": il or {}}
    return {kind: table(kind, entries[kind]) for kind in KINDS}


def simple(sig, form, key, extra=b""):
    return record(sig, 0, form, field(b"FULL", struct.pack("<I", key)) + extra)


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.en = {kind: {} for kind in KINDS}
        self.ua = {kind: {} for kind in KINDS}
        self.en[".strings"] = {7: b"Sample"}
        self.ua[".strings"] = {7: "Зразок".encode()}
        self.valid = item(0x01000001, 7, flags=0x40000,
                          raw=field(b"FULL", struct.pack("<I", 7)) + field(b"DATA", b"\x01\x02"))

    def test_group_identity_selection_and_binary_readback(self):
        # Split the same top group into two physical groups. Preserve both.
        master = plugin([audit.BASE], group(b"MISC", self.valid),
                        group(b"MISC", item(0x01000002, 7)))
        forms = pilot.index_records(master, pilot.MASTERS)
        selected, review, missing, bad = pilot.classify(master, forms, self.en, self.ua, set())
        self.assertEqual(len(selected), 2)
        self.assertFalse(missing or bad)
        result, counts = pilot.build_plugin(master, selected, self.ua)
        self.assertEqual(counts, {"overrides": 2, "groups": 2, "nontext_fields_verified": 1})
        self.assertNotIn(b"F4UABase.esp", result)
        header, _, _ = poc.record(result, 0, b"TES4")
        self.assertEqual(int.from_bytes(header[:4], "little"), 0)
        for changed in (result.replace(b"\x01\x02", b"\x01\x03"),
                        result.replace("Зразок".encode(), "Приклад".encode()[:len("Зразок".encode())]),
                        result.replace(b"DLCworkshop01.esm", b"DLCworkshop02.esm")):
            with self.assertRaises(ValueError):
                pilot.verify_plugin(changed, master, selected, self.ua)

    def test_holds_base_overlap_vmad_nested_format_and_structural(self):
        self.en[".strings"][8] = b"%d"
        self.ua[".strings"][8] = b"%s"
        master = plugin([audit.BASE], group(b"MISC",
            self.valid, item(2, 7), item(0x01000003, 7, raw=field(b"FULL", struct.pack("<I", 7)) + field(b"VMAD", b"opaque")),
            item(0x01000004, 8), item(0x01000005, 7),
            group(b"MISC", item(0x01000006, 7), detail=struct.pack("<II8s", 0x01000001, 7, bytes(8)))),
            group(b"QUST", simple(b"QUST", 0x01000007, 7)))
        forms = pilot.index_records(master, pilot.MASTERS)
        selected, rows, missing, issues = pilot.classify(master, forms, self.en, self.ua, {(pilot.OWNER, 5)})
        self.assertEqual(set(selected), {(pilot.OWNER, 1)})
        reasons = {r["form"]: r["reasons"] for r in rows}
        self.assertIn("base_owned", reasons["00000002"])
        self.assertIn("vmad", reasons["01000003"])
        self.assertIn("format_review", reasons["01000004"])
        self.assertIn("overlap", reasons["01000005"])
        self.assertIn("nested_or_nonmatching_group", reasons["01000006"])
        self.assertIn("signature_not_pilot", reasons["01000007"])
        self.assertEqual(set(issues), {(".strings", 8)})

    def test_no_cross_table_or_missing_id_fallback(self):
        master = plugin([audit.BASE], group(b"MISC", item(0x01000001, 8)))
        forms = pilot.index_records(master, pilot.MASTERS)
        self.en[".ilstrings"][8] = b"Other"
        self.ua[".ilstrings"][8] = b"Other"
        with self.assertRaisesRegex(ValueError, "unresolved"):
            pilot.classify(master, forms, self.en, self.ua, set())

    def test_unmapped_only_verified_base_binding_not_auto_delivered(self):
        en, ua = self.en, self.ua
        en[".strings"][0x88] = b"Same"
        ua[".strings"][0x88] = b"Different"
        base = plugin([], group(b"FURN", simple(b"FURN", 9, 0x88)))
        master = plugin([audit.BASE], group(b"MISC", self.valid))
        with patch.object(pilot, "UNMAPPED", {(".strings", 0x88): (9, b"FURN", b"FULL")}):
            rows = pilot.unmapped_report({(".strings", 0x88)}, master, pilot.index_records(master, pilot.MASTERS),
                      base, pilot.index_records(base, (audit.BASE,)), en, ua, en, en)
            self.assertFalse(rows[0]["same_ukrainian"])
            self.assertEqual(rows[0]["delivery"], "held_not_proven_unused")
            changed = plugin([audit.BASE], group(b"MISC", item(0x01000001, 7, raw=field(b"DATA", struct.pack("<I", 0x88)))))
            with self.assertRaisesRegex(ValueError, "evidence changed"):
                pilot.unmapped_report({(".strings", 0x88)}, changed, pilot.index_records(changed, pilot.MASTERS),
                      base, pilot.index_records(base, (audit.BASE,)), en, ua, en, en)

    def test_cue_is_held_without_runtime_authorization(self):
        en, ua = self.en, self.ua
        en[".ilstrings"][5] = b"<Synthetic cue>"
        ua[".ilstrings"][5] = "<Умовна позначка>".encode()
        master = plugin([audit.BASE], group(b"INFO", record(b"INFO", 0, 0x01000001,
                        field(b"NAM1", struct.pack("<I", 5)))))
        forms = pilot.index_records(master, pilot.MASTERS)
        issues = pilot.format_issues(en, ua)
        with patch.object(pilot, "CUES", {(".ilstrings", 5): 0x01000001}):
            rows = pilot.cue_report(issues, forms, master, en, ua)
            self.assertTrue(rows[0]["runtime_tokens_preserved"])
            self.assertEqual(rows[0]["delivery"], "held_pending_runtime_review")
            ua[".ilstrings"][5] = b"<Alias=other>"
            with self.assertRaisesRegex(ValueError, "plain"):
                pilot.cue_report(pilot.format_issues(en, ua), forms, master, en, ua)

    def test_overlap_diff_preserves_order_signal(self):
        a = [(b"LNAM", b"a"), (b"LNAM", b"b")]
        b = [(b"LNAM", b"b"), (b"LNAM", b"a")]
        self.assertEqual(pilot.difference_tags(a, b), {"tags": ["LNAM"], "field_order_changed": False})

    def test_plan_and_build_gates_with_synthetic_local_inputs(self):
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            data = Path(tmp)
            source = data / "F4UA.7z"
            source.write_bytes(b"synthetic archive")
            base = plugin([], group(b"CONT", simple(b"CONT", 9, 7, field(b"KSIZ", b"base"))))
            mod = plugin([audit.BASE], group(b"CONT", record(b"CONT", 0, 9,
                         field(b"FULL", b"Sample\0") + field(b"KSIZ", b"base"))), flags=0)
            master = plugin([audit.BASE], group(b"MISC", self.valid),
                            group(b"CONT", simple(b"CONT", 9, 7, field(b"KSIZ", b"dlc"))))
            other = plugin([audit.BASE], group(b"CONT", simple(b"CONT", 9, 7)))
            (data / audit.BASE).write_bytes(base)
            (data / pilot.OWNER).write_bytes(master)
            (data / audit.MODULES["robot"]).write_bytes(other)
            base_esp = data / "F4UABase.esp"
            base_esp.write_bytes(mod)
            en = raw_tables({7: b"Sample"})
            ua = raw_tables({7: "Зразок".encode()})
            (data / "Fallout4 - Interface.ba2").write_bytes(archive(audit.BASE, en))
            (data / "DLCworkshop01 - Main.ba2").write_bytes(archive(pilot.OWNER, en))
            pins = {"ARCHIVE_SHA": sha(source.read_bytes()), "PILOT_MASTER_SHA": sha(master),
                    "MASTER_SHA": sha(base), "BASE_ESP_SHA": sha(mod), "ENGLISH_SHA": pilot.hashes(en),
                    "UA_SHA": pilot.hashes(ua), "EXPECTED_COUNTS": {".strings": 1, ".dlstrings": 0, ".ilstrings": 0},
                    "EXPECTED_RECORDS": 2, "EXPECTED_BASE_OWNED": 1, "EXPECTED_CHANGED": 1,
                    "UNMAPPED": {}, "CUES": {}, "BASE_OVERLAPS": {9}}
            for name, value in pins.items():
                stack.enter_context(patch.object(pilot, name, value))
            stack.enter_context(patch.object(audit, "translated_tables", return_value=ua))
            stack.enter_context(patch.object(pilot, "base_tables", return_value=(en, ua)))
            audit_path = data / "audit.json"
            report = {"status": "audit_only_not_build_approval", "f4ua_sha256": pins["ARCHIVE_SHA"],
                      "base_matches_pinned": True, "masters": {pilot.OWNER: {"sha256": sha(master), "masters": [audit.BASE]}},
                      "modules": {pilot.OWNER: {"english_sha256": pilot.hashes(en), "f4ua_sha256": pilot.hashes(ua)}}}
            audit_path.write_text(json.dumps(report))
            before = {p.name: sha(p.read_bytes()) for p in data.iterdir()}
            plan, candidate = pilot.prepare(data, source, "unused", audit_path, base_esp)
            self.assertIsNone(candidate)
            self.assertEqual(plan["selected_records"], 1)
            self.assertEqual(plan["held_changed_records"], 1)
            self.assertEqual(plan["overlaps"][0]["other_sources"], ["F4UABase.esp", audit.MODULES["robot"]])
            self.assertEqual(plan["overlaps"][0]["dlc_vs_base_esp"]["tags"], ["KSIZ"])
            with self.assertRaisesRegex(ValueError, "plan hash mismatch"):
                pilot.prepare(data, source, "unused", audit_path, base_esp, approved_plan="wrong")
            final, candidate = pilot.prepare(data, source, "unused", audit_path, base_esp, approved_plan=plan["plan_sha256"])
            self.assertEqual(final["readback"]["overrides"], 1)
            self.assertEqual(sha(candidate), final["readback"]["sha256"])
            self.assertEqual(before, {p.name: sha(p.read_bytes()) for p in data.iterdir()})
            # A changed stock table cannot be accepted by the old audit.
            (data / "DLCworkshop01 - Main.ba2").write_bytes(archive(pilot.OWNER, raw_tables({7: b"Changed"})))
            with self.assertRaisesRegex(ValueError, "fingerprints"):
                pilot.prepare(data, source, "unused", audit_path, base_esp)

    def test_private_candidate_destination_and_no_overwrite(self):
        # Match the resolved project root even when Windows TEMP uses a short path (RUNNER~1).
        with tempfile.TemporaryDirectory() as tmp, patch.object(pilot, "ROOT", Path(tmp).resolve()):
            candidate = b"fixture"
            plan = {"readback": {"sha256": sha(candidate)}}
            dest = pilot.save_candidate(plan, candidate, "test")
            self.assertEqual(dest, Path(tmp).resolve() / "build/phase4/pilot-test")
            self.assertEqual((dest / pilot.PILOT).read_bytes(), candidate)
            with self.assertRaisesRegex(ValueError, "already exists"):
                pilot.save_candidate(plan, candidate, "test")
            with self.assertRaisesRegex(ValueError, "run name"):
                pilot.save_candidate(plan, candidate, "../data")


class VoiceArchiveGateTests(unittest.TestCase):
    def test_only_explicitly_verified_v7_robot_voice_archive_can_be_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            owner = audit.MODULES["robot"]
            en = raw_tables({1: b"Sample"})
            (data / "DLCRobot - Main.ba2").write_bytes(archive(owner, en))
            voice = data / "DLCRobot - Voices_en.ba2"
            voice.write_bytes(struct.pack("<4sI4sIQ", b"BTDX", 7, b"GNRL", 0, 24))
            files = audit.index_data(data)
            with self.assertRaisesRegex(ValueError, "version"):
                audit.english_tables(files, owner)
            with self.assertRaisesRegex(ValueError, "header/hash"):
                audit.english_tables(files, owner, robot_voice_sha256="wrong")
            received, origins = audit.english_tables(files, owner, robot_voice_sha256=sha(voice.read_bytes()))
            self.assertEqual(received, en)
            self.assertEqual(set(origins.values()), {"DLCRobot - Main.ba2"})
            for version, kind in ((8, b"GNRL"), (7, b"DX10")):
                voice.write_bytes(struct.pack("<4sI4sIQ", b"BTDX", version, kind, 0, 24))
                with self.assertRaisesRegex(ValueError, "header/hash"):
                    audit.english_tables(files, owner, robot_voice_sha256=sha(voice.read_bytes()))


if __name__ == "__main__":
    unittest.main()
