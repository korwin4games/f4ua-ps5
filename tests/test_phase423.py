"""Synthetic-only continuation tests. Never include game assets."""
from contextlib import ExitStack
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import phase423 as ext, phase42 as pilot, phase4_audit as audit
from tools import base_assets as assets
from tools.phase12_inputs import ba2_directory, sha
from test_phase42 import group, plugin, raw_tables, simple
from test_phase4_audit import archive, field, item, record


class ContinuationTests(unittest.TestCase):
    def setUp(self):
        self.order = [audit.BASE, pilot.OWNER, ext.BASE_ESP]
        self.ua = {".strings": {7: b"New"}, ".dlstrings": {}, ".ilstrings": {}}
        self.form = (audit.BASE, 9)
        self.reviewed = patch.object(ext, "REVIEWED", {9: b"FLST"})
        self.reviewed.start()
        self.addCleanup(self.reviewed.stop)

    def fixture(self, *, other=False, mismatch=False, repaired=False, changed_tag=False, flags=0):
        stock_fields = field(b"LNAM", struct.pack("<I", 23))
        mod_fields = field(b"LNAM", struct.pack("<I", 24)) if repaired else stock_fields
        dlc_fields = field(b"LNAM", struct.pack("<I", 25))
        if changed_tag:
            dlc_fields += field(b"DATA", b"other")
        base = plugin([], group(b"FLST", simple(b"FLST", 9, 7, stock_fields)))
        mod = plugin([audit.BASE], group(b"FLST", record(b"FLST", flags, 9,
                     field(b"FULL", (b"Different" if mismatch else b"New") + bytes(1)) + mod_fields)), flags=0)
        master = plugin([audit.BASE], group(b"FLST", simple(b"FLST", 9, 7, dlc_fields)),
                        group(b"MISC", item(0x01000001, 7)))
        source = pilot.index_records(master, pilot.MASTERS)
        base_refs = pilot.index_records(base, (audit.BASE,))
        mods = pilot.index_records(mod, (audit.BASE, ext.BASE_ESP))
        overlaps = {self.form: [ext.BASE_ESP] + ([audit.MODULES["robot"]] if other else [])}
        order = self.order if not other else [audit.BASE, pilot.OWNER, audit.MODULES["robot"], ext.BASE_ESP]
        result = ext.compatibility(order, master, base, mod, source, base_refs, mods, overlaps, self.ua)
        return result, master

    def test_compatibility_copies_exact_dlc_nontext_and_owns_no_new_records(self):
        (selected, rows), master = self.fixture()
        self.assertEqual(list(selected), [self.form])
        self.assertEqual(rows[0]["delivery"], "compat_candidate")
        self.assertEqual(rows[0]["stock_winner"], pilot.OWNER)
        self.assertEqual(rows[0]["current_winner"], ext.BASE_ESP)
        with self.assertRaises(ValueError):
            pilot.build_plugin(master, selected, self.ua)
        data, counts = pilot.build_plugin(master, selected, self.ua, allowed_owners=(audit.BASE,))
        self.assertEqual(counts["overrides"], 1)
        self.assertEqual(list(pilot.index_records(data, (*pilot.MASTERS, ext.COMPAT))), [self.form])
        with self.assertRaises(ValueError):
            pilot.verify_plugin(data.replace(struct.pack("<I", 25), struct.pack("<I", 26)),
                                master, selected, self.ua, allowed_owners=(audit.BASE,))

    def test_holds_instead_of_overwriting_other_or_approved_changes(self):
        for kw, reason in (("other", "other_official_override"), ("mismatch", "localized_full_disagrees"),
                           ("repaired", "base_nontext_or_flags_changed"), ("changed_tag", "unreviewed_dlc_nontext_difference"),
                           ("flags", "base_nontext_or_flags_changed")):
            with self.subTest(kw=kw):
                (selected, rows), _ = self.fixture(**{kw: True if kw != "flags" else 0x800})
                self.assertFalse(selected)
                self.assertIn(reason, rows[0]["reasons"])

    def test_profile_is_exact_and_dependency_ordered(self):
        robot, coast = audit.MODULES["robot"], audit.MODULES["coast"]
        installed = {robot: {"masters": [audit.BASE]}, coast: {"masters": [audit.BASE, robot]}}
        order = [audit.BASE, pilot.OWNER, robot, coast, ext.BASE_ESP]
        self.assertEqual(ext.validate_profile([n.lower() for n in order], installed), order)
        for bad in (order + ["Other.esp"], order[:-1], order[:-1] + [robot],
                    [audit.BASE, pilot.OWNER, coast, robot, ext.BASE_ESP], order[::-1], "not a list"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ext.validate_profile(bad, installed)

    def test_archive_holds_unmapped_and_format_in_own_tables(self):
        en = {".strings": {1: b"Old", 2: b"Keep", 3: b"Old", 4: b"Same"},
              ".dlstrings": {2: b"Original"}, ".ilstrings": {1: b"<Cue>"}}
        ua = {".strings": {1: b"New", 2: b"New", 3: b"New", 4: b"Same"},
              ".dlstrings": {2: b"New"}, ".ilstrings": {1: b"<Other>"}}
        merged, rows = ext.archive_tables(en, ua, {(".strings", 2)}, {(".ilstrings", 1)}, {(".strings", 1)})
        self.assertEqual(merged[".strings"], {1: b"New", 2: b"Keep", 3: b"New", 4: b"Same"})
        self.assertEqual(merged[".ilstrings"], en[".ilstrings"])
        self.assertEqual(merged[".dlstrings"], ua[".dlstrings"])
        self.assertEqual({r["delivery"] for r in rows}, {"held_unmapped", "held_format", "unchanged",
                         "inline_and_archive", "archive_only_candidate"})
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "DLCworkshop01 - Main.ba2"
            raw = raw_tables(en[".strings"], en[".dlstrings"], en[".ilstrings"])
            p.write_bytes(archive(pilot.OWNER, raw, compressed=True))
            files = audit.index_data(p.parent)
            original, origins = audit.english_tables(files, pilot.OWNER)
            blob = ext.pack_tables(files, origins, original, merged)
            self.assertEqual(blob, ext.pack_tables(files, origins, original, merged))
            stream = io.BytesIO(blob)
            rows = list(ba2_directory(stream))
            self.assertEqual({r[0] for r in rows}, audit.table_names(pilot.OWNER).keys())
            self.assertEqual(len(rows), 3)
            self.assertTrue(all(r[2] == 0 for r in rows))
            self.assertEqual({r[0]: assets.extract(stream, r) for r in rows},
                             {name: assets.encode_table(kind, merged[kind]) for name, kind in audit.table_names(pilot.OWNER).items()})
            p.write_bytes(archive(pilot.OWNER, raw_tables({1: b"Changed"})))
            with self.assertRaisesRegex(ValueError, "changed"):
                ext.pack_tables(files, origins, original, merged)

    def test_plan_build_real_pipeline_and_determinism(self):
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            data = Path(tmp)
            source_archive = data / "F4UA.7z"
            source_archive.write_bytes(b"synthetic archive")
            base = plugin([], group(b"FLST", simple(b"FLST", 9, 7, field(b"LNAM", struct.pack("<I", 23)))))
            mod = plugin([audit.BASE], group(b"FLST", record(b"FLST", 0, 9,
                         field(b"FULL", b"New" + bytes(1)) + field(b"LNAM", struct.pack("<I", 23)))), flags=0)
            master = plugin([audit.BASE], group(b"MISC", item(0x01000001, 7)),
                            group(b"FLST", simple(b"FLST", 9, 7, field(b"LNAM", struct.pack("<I", 25)))))
            base_esp = data / ext.BASE_ESP
            for path, blob in ((data / audit.BASE, base), (data / pilot.OWNER, master), (base_esp, mod)):
                path.write_bytes(blob)
            en, ua = raw_tables({7: b"Old"}), raw_tables({7: b"New"})
            (data / "Fallout4 - Interface.ba2").write_bytes(archive(audit.BASE, en))
            (data / "DLCworkshop01 - Main.ba2").write_bytes(archive(pilot.OWNER, en))
            pins = {"ARCHIVE_SHA": sha(source_archive.read_bytes()), "PILOT_MASTER_SHA": sha(master),
                    "MASTER_SHA": sha(base), "BASE_ESP_SHA": sha(mod), "ENGLISH_SHA": pilot.hashes(en),
                    "UA_SHA": pilot.hashes(ua), "EXPECTED_COUNTS": {".strings": 1, ".dlstrings": 0, ".ilstrings": 0},
                    "EXPECTED_RECORDS": 2, "EXPECTED_BASE_OWNED": 1, "EXPECTED_CHANGED": 1,
                    "UNMAPPED": {}, "CUES": {}, "BASE_OVERLAPS": {9}}
            for name, value in pins.items():
                stack.enter_context(patch.object(pilot, name, value))
            stack.enter_context(patch.object(audit, "translated_tables", return_value=ua))
            stack.enter_context(patch.object(pilot, "base_tables", return_value=(en, ua)))
            audit_path = data / "audit.json"
            audit_path.write_text(json.dumps({"status": "audit_only_not_build_approval", "f4ua_sha256": pins["ARCHIVE_SHA"],
                "base_matches_pinned": True, "masters": {pilot.OWNER: {"sha256": sha(master), "masters": [audit.BASE]}},
                "modules": {pilot.OWNER: {"english_sha256": pilot.hashes(en), "f4ua_sha256": pilot.hashes(ua)}}}))
            args = (data, source_archive, "unused", audit_path, base_esp)
            previous, _ = pilot.prepare(*args)
            _, baseline = pilot.prepare(*args, approved_plan=previous["plan_sha256"])
            stack.enter_context(patch.object(ext, "PILOT_SHA", sha(baseline)))
            before = {p.name: sha(p.read_bytes()) for p in data.iterdir()}
            plan, artifacts = ext.prepare(*args, self.order)
            self.assertIsNone(artifacts)
            self.assertEqual(plan["parent_plan_sha256"], previous["plan_sha256"])
            with self.assertRaisesRegex(ValueError, "plan hash mismatch"):
                ext.prepare(*args, self.order, approved_plan="wrong")
            approved = plan["plan_sha256"]
            first, a = ext.prepare(*args, self.order, approved_plan=approved)
            second, b = ext.prepare(*args, self.order, approved_plan=approved)
            self.assertEqual((first, a), (second, b))
            self.assertEqual(a[pilot.PILOT], baseline)
            self.assertEqual(set(a), {pilot.PILOT, ext.ARCHIVE, ext.COMPAT})
            self.assertEqual(before, {p.name: sha(p.read_bytes()) for p in data.iterdir()})
            stack.enter_context(patch.object(pilot, "ROOT", data.resolve()))
            dest = ext.save_candidate(first, a, "one")
            self.assertEqual({p.name for p in dest.iterdir()}, {*a, "plan.json"})
            with self.assertRaisesRegex(ValueError, "already exists"):
                ext.save_candidate(first, a, "one")
            with self.assertRaisesRegex(ValueError, "readback"):
                ext.save_candidate(first, {**a, ext.ARCHIVE: b"tampered"}, "two")
            self.assertFalse((dest.parent / "continuation-two").exists())


if __name__ == "__main__":
    unittest.main()
