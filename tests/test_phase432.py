"""Synthetic Vault-Tec conversion and coexistence checks."""
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import phase43 as dlc, phase432 as vault, phase42 as pilot, phase423 as ww, phase4_audit as audit
from tools.phase12_inputs import sha, ba2_directory, parse_tables
from test_phase42 import group, plugin, raw_tables
from test_phase4_audit import archive, field, item, record


def slot(tag, sid):
    return field(tag, struct.pack("<I", sid))


class VaultInventory(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual({k: v[1] for k, v in dlc.inventory(vault.OWNER).items()},
                         {".strings": 1332, ".dlstrings": 72, ".ilstrings": 915})


class VaultTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = self.root = Path(tmp.name).resolve()
        deps = [audit.BASE, vault.CONTRAPTIONS]
        lines = b"".join(slot(b"NAM1", i) for i in (0, 7, 7, 8, 9))
        quest = (slot(b"FULL", 7) + slot(b"CNAM", 7) + slot(b"QOBJ", 1) + slot(b"NNAM", 10)
                 + field(b"ANAM", bytes(4)) + field(b"NNAM", b"developer") + field(b"VMAD", b"opaque"))
        master = plugin(deps, group(b"MISC", item(0x02000001, 7)),
                        group(b"DIAL", record(b"DIAL", 0, 0x02000002, slot(b"FULL", 7)),
                              group(b"INFO", record(b"INFO", 0, 0x02000003, lines),
                                    detail=struct.pack("<II8s", 0x02000002, 7, bytes(8)))),
                        group(b"QUST", record(b"QUST", 0, 0x01000004, quest)))
        base = plugin([])
        wasteland = plugin([audit.BASE])
        contraptions = plugin([audit.BASE], group(b"QUST", record(b"QUST", 0, 0x01000004, slot(b"FULL", 7))))
        mod = plugin([audit.BASE], flags=0)
        for name, blob in ((audit.BASE, base), (pilot.OWNER, wasteland), (vault.CONTRAPTIONS, contraptions),
                           (vault.OWNER, master), (ww.BASE_ESP, mod)):
            (root / name).write_bytes(blob)
        source = root / "source.7z"
        source.write_bytes(b"fixture")
        self.en = raw_tables({7: b"Name", 10: b"Goal"}, {7: b"Journal"},
                             {7: b"Line", 8: b"Keep %d", 9: b"Same", 10: b"Unknown"})
        self.ua = raw_tables({7: b"New", 10: b"Target"}, {7: b"Entry"},
                             {7: "Репліка".encode(), 8: b"Changed %s", 9: b"Same", 10: b"Other"})
        (root / "DLCworkshop03 - Main.ba2").write_bytes(archive(vault.OWNER, self.en))
        profile = [audit.BASE, pilot.OWNER, vault.CONTRAPTIONS, vault.OWNER, ww.BASE_ESP]
        report = {"status": "audit_only_not_build_approval", "base_matches_pinned": True,
                  "f4ua_sha256": sha(b"fixture"), "masters": audit.master_graph(audit.index_data(root), profile[1:-1]),
                  "modules": {vault.OWNER: {"english_sha256": pilot.hashes(self.en), "f4ua_sha256": pilot.hashes(self.ua)}}}
        (root / "audit.json").write_text(json.dumps(report))
        self.args = ("workshop03", root, source, "tar", root / "audit.json", root / ww.BASE_ESP, profile)
        d = {pilot.PILOT: plugin(pilot.MASTERS, flags=0), ww.COMPAT: plugin(pilot.MASTERS, flags=0),
             ww.ARCHIVE: b"Wasteland"}
        c = {vault.ESP: plugin([audit.BASE, vault.CONTRAPTIONS], group(b"QUST", record(b"QUST", 0, 0x01000004,
             field(b"FULL", b"Conflict" + bytes(1)))), flags=0), vault.ARCHIVE: b"Contraptions"}
        for name, blob in {**d, **c}.items():
            (root / name).write_bytes(blob)
        inventory = {k: (sha(self.ua[k]), len(v)) for k, v in parse_tables(self.ua).items()}
        for mock in (patch.multiple(pilot, MASTER_SHA=sha(base), BASE_ESP_SHA=sha(mod),
                                    ARCHIVE_SHA=sha(b"fixture"), PILOT_MASTER_SHA=sha(wasteland), ROOT=root),
                     patch.object(dlc, "inventory", return_value=inventory),
                     patch.object(audit, "translated_tables", return_value=self.ua),
                     patch.object(dlc, "D_HASHES", pilot.hashes(d)), patch.object(vault, "HASHES", pilot.hashes(c))):
            mock.start()
            self.addCleanup(mock.stop)

    def test_dialogue_and_quest_bindings(self):
        plan, empty = dlc.prepare(*self.args)
        self.assertIsNone(empty)
        self.assertEqual(plan["readback"]["overrides"], 1)
        self.assertEqual(plan["dialogue_counts"], {"held_format": 1, "unchanged": 1,
                                                   "held_unmapped": 1, "archive_only_candidate": 1})
        by_id = {int(r["id"], 16): r["bindings"] for r in plan["dialogue_review"]}
        self.assertEqual([b["occurrence"] for b in by_id[7]], [1, 2])
        self.assertFalse(by_id[10])
        self.assertEqual([(r["field"], r["table"]) for r in plan["quest_and_topic_fields"]],
                         [("FULL", ".strings"), ("FULL", ".strings"), ("CNAM", ".dlstrings"), ("NNAM", ".strings")])
        self.assertTrue(all(r["winner"] == vault.OWNER for r in plan["quest_and_topic_fields"]))

    def test_roundtrip_no_voice_script_or_quest_overrides(self):
        plan, _ = dlc.prepare(*self.args)
        _, a = dlc.prepare(*self.args, approved_plan=plan["plan_sha256"])
        _, b = dlc.prepare(*self.args, approved_plan=plan["plan_sha256"])
        self.assertEqual(a, b)
        self.assertEqual(set(a), {"F4UAVaultTec.esp", "F4UAVaultTec - Main.ba2"})
        forms = pilot.index_records(a["F4UAVaultTec.esp"], plan["plugin_masters"])
        self.assertEqual(list(forms), [(vault.OWNER, 1)])
        stream = io.BytesIO(a["F4UAVaultTec - Main.ba2"])
        rows = list(ba2_directory(stream))
        self.assertEqual(len(rows), 3)
        tables = parse_tables({audit.table_names(vault.OWNER)[r[0]]: ww.assets.extract(stream, r) for r in rows})
        self.assertEqual(tables[".ilstrings"], {**parse_tables(self.en)[".ilstrings"], 7: "Репліка".encode()})
        self.assertEqual(tables[".strings"][7], b"New")
        self.assertEqual(tables[".dlstrings"][7], b"Entry")

    def test_three_modules_and_approval(self):
        solo, _ = dlc.prepare(*self.args)
        opts = dict(wasteland=self.root, contraptions=self.root)
        combined, _ = dlc.prepare(*self.args, **opts)
        self.assertEqual(combined["candidate_order"][-5:],
                         [ww.BASE_ESP, pilot.PILOT, vault.ESP, "F4UAVaultTec.esp", ww.COMPAT])
        self.assertEqual(combined["overlaps"][0]["winner"], vault.ESP)
        self.assertEqual(combined["quest_and_topic_fields"][-1]["winner"], vault.ESP)
        with self.assertRaisesRegex(ValueError, "plan hash"):
            dlc.prepare(*self.args, **opts, approved_plan=solo["plan_sha256"])
        final, artifacts = dlc.prepare(*self.args, **opts, approved_plan=combined["plan_sha256"])
        self.assertEqual(final["artifact_sha256"], pilot.hashes(artifacts))

    def test_changed_contraptions_inputs(self):
        for name in (vault.ESP, vault.ARCHIVE):
            path = self.root / name
            before = path.read_bytes()
            path.write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                dlc.prepare(*self.args, contraptions=self.root)
            path.write_bytes(before)
        with self.assertRaisesRegex(ValueError, "own control"):
            dlc.prepare("workshop02", *self.args[1:], contraptions=self.root)

    def test_wrong_companion_master_order(self):
        bad = plugin([vault.CONTRAPTIONS, audit.BASE], flags=0)
        (self.root / vault.ESP).write_bytes(bad)
        with patch.dict(vault.HASHES, {vault.ESP: sha(bad)}), self.assertRaisesRegex(ValueError, "order mismatch"):
            dlc.prepare(*self.args, contraptions=self.root)

    def add_menu(self, *, links=None, extra=b"", baseline=b""):
        def append(name, data):
            path = self.root / name
            path.write_bytes(path.read_bytes() + data)
            return sha(path.read_bytes())

        def menu(title, body):
            return group(b"FLST", record(b"FLST", 0, vault.MENU[1],
                         field(b"EDID", b"FixtureMenu" + bytes(1)) + title + body))

        targets = [0x02000000 + i for i in range(30, 38)] + [0x01000004, 0x51]
        if links is None:
            links = targets
        pilot.MASTER_SHA = append(audit.BASE, menu(slot(b"FULL", 7), b"") + group(b"MISC", item(0x51, 7)))
        pilot.BASE_ESP_SHA = append(ww.BASE_ESP, menu(field(b"FULL", b"Base title" + bytes(1)), baseline))
        append(vault.OWNER, menu(slot(b"FULL", 7), b"".join(slot(b"LNAM", v) for v in links) + extra)
               + group(b"MISC", *(item(v, 0) for v in targets[:8])))
        path = self.root / "audit.json"
        report = json.loads(path.read_text())
        report["masters"] = audit.master_graph(audit.index_data(self.root), self.args[-1][1:-1])
        path.write_text(json.dumps(report))
        return targets

    def test_vault_menu_solo_combined_exact_order_and_old_outputs(self):
        links = self.add_menu()
        patches = []
        for opts in ({}, dict(wasteland=self.root, contraptions=self.root)):
            control, _ = dlc.prepare(*self.args, **opts)
            _, old = dlc.prepare(*self.args, **opts, approved_plan=control["plan_sha256"])
            plan, _ = dlc.prepare(*self.args, **opts, vault_compat=True)
            with self.assertRaisesRegex(ValueError, "plan hash"):
                dlc.prepare(*self.args, **opts, vault_compat=True, approved_plan=control["plan_sha256"])
            _, files = dlc.prepare(*self.args, **opts, vault_compat=True, approved_plan=plan["plan_sha256"])
            blob = files.pop(vault.COMPAT)
            patches.append(blob)
            self.assertEqual(files, old)
            self.assertEqual(plan["candidate_order"][-(3 if opts else 2):],
                             ["F4UAVaultTec.esp", vault.COMPAT] + ([ww.COMPAT] if opts else []))
            overlap = next(r for r in plan["overlaps"] if r["object_id"] == "24A046")
            self.assertEqual((overlap["control_winner"], overlap["winner"]), (ww.BASE_ESP, vault.COMPAT))
            names = (*plan["plugin_masters"], vault.COMPAT)
            forms = pilot.index_records(blob, names)
            self.assertEqual(list(forms), [vault.MENU])
            raw, fields = vault.menu_fields(blob, forms[vault.MENU])
            self.assertEqual(pilot.inline_full(raw), [b"Base title"])
            self.assertEqual(vault.menu_links(fields, names), [pilot.form_key(v, names) for v in links])
            self.assertEqual(len(plan["vault_compat"]["ordered_links"]), 10)
        self.assertEqual(*patches)

    def test_missing_menu_reference(self):
        self.add_menu(links=[0x02000000 + i for i in range(30, 40)])
        with self.assertRaisesRegex(ValueError, "missing or deleted"):
            dlc.prepare(*self.args, vault_compat=True)

    def test_duplicate_menu_reference(self):
        self.add_menu(links=[0x0200001E] * 10)
        with self.assertRaisesRegex(ValueError, "ten distinct"):
            dlc.prepare(*self.args, vault_compat=True)

    def test_rejects_nonempty_base_menu(self):
        self.add_menu(baseline=slot(b"LNAM", 0x51))
        with self.assertRaisesRegex(ValueError, "baseline"):
            dlc.prepare(*self.args, vault_compat=True)

    def test_unreviewed_menu_field(self):
        self.add_menu(extra=field(b"VMAD", b"opaque"))
        with self.assertRaisesRegex(ValueError, "unreviewed Vault menu field"):
            dlc.prepare(*self.args, vault_compat=True)

    def test_vault_patch_scope_and_index(self):
        with self.assertRaisesRegex(ValueError, "override chain"):
            dlc.prepare(*self.args, vault_compat=True)
        with self.assertRaisesRegex(ValueError, "requires workshop03"):
            dlc.prepare("workshop02", *self.args[1:], vault_compat=True)
        with self.assertRaisesRegex(ValueError, "FormID"):
            vault.menu_links([(b"LNAM", struct.pack("<I", 0x05000001))], (audit.BASE, vault.OWNER))
