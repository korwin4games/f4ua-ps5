"""Synthetic Base-only and mixed Workshop profiles, with no Compat inputs."""
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import phase4321 as safe, phase42 as pilot, phase423 as ww, phase4_audit as audit, poc
from tools.phase12_inputs import sha
from tools.phase12_records import pack_record, plugin_header
from test_phase42 import group, plugin, raw_tables, simple
from test_phase4_audit import archive, field, record


class SafeBaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.ids = {form: n for n, form in enumerate(safe.TARGETS, 1)}
        self.labels = {n: f"Name {n}".encode() for n in self.ids.values()}
        self.original = []
        self.inline = []
        self.retained = group(b"QUST", group(b"DIAL", record(b"DIAL", 0, 99, field(b"DATA", b"opaque"))))
        for form, sig in safe.TARGETS.items():
            n = self.ids[form]
            self.original.append(group(sig, simple(sig, form, n)))
            self.inline.append(group(sig, record(sig, 0, form, field(b"FULL", self.labels[n] + bytes(1)))))
        self.stock = plugin([], *self.original)
        self.esp = pack_record(b"TES4", *plugin_header(13)) + b"".join(self.inline) + self.retained
        self.ba2 = archive(audit.BASE, raw_tables(self.labels))
        for name, data in ((ww.BASE_ESP, self.esp), (safe.BASE_ARCHIVE, self.ba2), (audit.BASE, self.stock)):
            (self.root / name).write_bytes(data)
        for mock in (patch.multiple(pilot, MASTER_SHA=sha(self.stock), BASE_ESP_SHA=sha(self.esp), ROOT=self.root),
                     patch.object(safe.phase54, "GENERAL_SHA", sha(self.ba2))):
            mock.start()
            self.addCleanup(mock.stop)

    def workshop(self):
        modules, packages = {}, {}
        for module, names in safe.PACKAGES.items():
            owner = audit.MODULES[module]
            modules[module] = self.root
            groups = []
            for form, sig in safe.TARGETS.items():
                if module != ("workshop03" if form == safe.vault.MENU[1] else "workshop01"):
                    continue
                links = b"".join(field(b"LNAM", struct.pack("<I", 0x01000000 + i)) for i in range(1, 11))
                groups.append(group(sig, simple(sig, form, self.ids[form], links if sig == b"FLST" else b"")))
            (self.root / owner).write_bytes(plugin([audit.BASE], *groups))
            packages[module] = {}
            for name in names:
                blob = (plugin([audit.BASE, owner], flags=0) if name.endswith(".esp")
                        else archive(owner, raw_tables(self.labels)))
                (self.root / name).write_bytes(blob)
                packages[module][name] = sha(blob)
        mock = patch.object(safe, "PACKAGES", packages)
        mock.start()
        self.addCleanup(mock.stop)
        profile = [audit.BASE, *[audit.MODULES[m] for m in modules], ww.BASE_ESP]
        report = {"status": "audit_only_not_build_approval",
                  "masters": audit.master_graph(audit.index_data(self.root), profile[:-1])}
        return modules, dict(profile=profile, audited=report)

    def test_no_dlc_and_empty_physical_groups(self):
        plan, empty = safe.prepare(self.root, self.root)
        self.assertIsNone(empty)
        self.assertEqual(plan["candidate_order"], [audit.BASE, ww.BASE_ESP])
        _, files = safe.prepare(self.root, self.root, approved=plan["plan_sha256"])
        self.assertEqual(files, {ww.BASE_ESP: pack_record(b"TES4", *plugin_header(3)) + self.retained,
                                 safe.BASE_ARCHIVE: self.ba2})
        self.assertEqual(len(plan["excluded"]), 5)
        self.assertEqual({r["table_source"] for r in plan["excluded"]}, {"base_ba2"})
        self.assertEqual((self.root / ww.BASE_ESP).read_bytes(), self.esp)

    def test_partial_group_and_untouched_neighbor(self):
        keep = record(b"CONT", 0, 0x51, field(b"DATA", b"keep"))
        original = pack_record(b"TES4", *plugin_header(14)) + group(b"CONT", self.inline[0][24:], keep)
        original += b"".join(self.inline[1:]) + self.retained
        expected = pack_record(b"TES4", *plugin_header(5)) + group(b"CONT", keep) + self.retained
        self.assertEqual(safe.strip(original), expected)

    def test_all_module_subsets_same_base_no_compat(self):
        prior, _ = safe.prepare(self.root, self.root)
        modules, opts = self.workshop()
        for mask in range(8):
            chosen = {m: d for i, (m, d) in enumerate(modules.items()) if mask & (1 << i)}
            plan, _ = safe.prepare(self.root, self.root, chosen, **opts)
            self.assertEqual(plan["artifact_sha256"][ww.BASE_ESP], prior["artifact_sha256"][ww.BASE_ESP])
            self.assertEqual(len(plan["base_intersections"]), 5)
            self.assertEqual(sum(r["table_source"] == "localized_dlc_ba2" for r in plan["excluded"]),
                             4 * ("workshop01" in chosen) + ("workshop03" in chosen))
            self.assertEqual(len(plan["artifact_sha256"]), 2 + 2 * len(chosen))
            self.assertFalse(any("Compat" in name for name in plan["artifact_sha256"]))
            with self.assertRaisesRegex(ValueError, "plan hash"):
                safe.prepare(self.root, self.root, chosen, **opts, approved=prior["plan_sha256"])
        _, files = safe.prepare(self.root, self.root, chosen, **opts, approved=plan["plan_sha256"])
        self.assertEqual(pilot.hashes(files), plan["artifact_sha256"])
        dest = ww.save_private(plan, files, "fixture", "safe-base")
        self.assertEqual({p.name for p in dest.iterdir()}, {*files, "plan.json"})

    def test_missing_dlc_and_wrong_graph(self):
        with self.assertRaisesRegex(ValueError, "missing DLC"):
            safe.prepare(self.root, self.root, {"workshop01": self.root})
        modules, opts = self.workshop()
        opts["audited"]["masters"][pilot.OWNER]["sha256"] = "other"
        with self.assertRaisesRegex(ValueError, "audit"):
            safe.prepare(self.root, self.root, modules, **opts)

    def test_rejects_fallback_mismatch(self):
        self.labels[1] = b"Different"
        blob = archive(audit.BASE, raw_tables(self.labels))
        (self.root / safe.BASE_ARCHIVE).write_bytes(blob)
        with patch.object(safe.phase54, "GENERAL_SHA", sha(blob)), self.assertRaisesRegex(ValueError, "nontext"):
            safe.prepare(self.root, self.root)

    def test_dlc_cannot_restore_excluded_override(self):
        modules, opts = self.workshop()
        blob = plugin(pilot.MASTERS, self.inline[0], flags=0)
        (self.root / pilot.PILOT).write_bytes(blob)
        safe.PACKAGES["workshop01"][pilot.PILOT] = sha(blob)
        with self.assertRaisesRegex(ValueError, "dependencies or override"):
            safe.prepare(self.root, self.root, modules, **opts)

    def test_unexpected_override_chain(self):
        modules, opts = self.workshop()
        other = audit.MODULES["workshop02"]
        (self.root / other).write_bytes(plugin([audit.BASE], self.original[0]))
        opts["audited"]["masters"][other]["sha256"] = sha((self.root / other).read_bytes())
        with self.assertRaisesRegex(ValueError, "unreviewed override"):
            safe.prepare(self.root, self.root, modules, **opts)

    def test_full_six_dlc_scan_preserves_unrelated_conflict(self):
        modules, opts = self.workshop()
        for name in audit.MODULES.values():
            if name not in opts["profile"]:
                groups = [group(b"DIAL", record(b"DIAL", 0, 99, b""))] if name == audit.MODULES["robot"] else []
                (self.root / name).write_bytes(plugin([audit.BASE], *groups))
                opts["profile"].insert(-1, name)
        opts["audited"]["masters"] = audit.master_graph(audit.index_data(self.root), opts["profile"][:-1])
        plan, _ = safe.prepare(self.root, self.root, modules, **opts)
        self.assertTrue(plan["full_six_dlc_scan"])
        held = [row for row in plan["base_intersections"] if not row["removed_from_base"]]
        self.assertEqual([row["form"] for row in held], ["00000063"])
        self.assertEqual(held[0]["changed_tags"], ["DATA"])
        self.assertEqual(held[0]["priority_hint"], "P1")
        self.assertTrue(held[0]["requires_review"])

    def test_release_names_and_approval(self):
        modules, opts = self.workshop()
        original, _ = safe.prepare(self.root, self.root, modules, **opts)
        with patch.object(safe.phase54, "SAFE_ESP_SHA", sha(safe.strip(self.esp))):
            plan, _ = safe.prepare(self.root, self.root, modules, candidate=True, **opts)
            with self.assertRaisesRegex(ValueError, "plan hash"):
                safe.prepare(self.root, self.root, modules, candidate=True, approved=original["plan_sha256"], **opts)
            _, files = safe.prepare(self.root, self.root, modules, candidate=True,
                                    approved=plan["plan_sha256"], **opts)
        self.assertEqual(len(files), 8)
        self.assertFalse(any("Pilot" in k or "Compat" in k for k in files))
        self.assertIn("F4UAWasteland.esp", plan["candidate_order"])
        for source in (pilot.PILOT, ww.ARCHIVE):
            self.assertEqual(files[source.replace("Pilot", "")], (self.root / source).read_bytes())

    def test_candidate_rejects_unverified_base(self):
        with self.assertRaisesRegex(ValueError, "candidate Base"):
            safe.prepare(self.root, self.root, candidate=True)

    def test_no_partial_rename(self):
        for name in (ww.ARCHIVE, pilot.PILOT, "F4UAWasteland.esp"):
            with self.assertRaises(ValueError):
                safe.candidate_names({name: b"x"}, [])

    def test_review_priorities(self):
        for sig, tag, expected in [(b"CONT", b"FULL", "P3"), (b"FLST", b"LNAM", "P1"),
                                   (b"LCTN", b"FULL", "P2"), (b"CONT", b"DATA", "P1")]:
            a, b = field(tag, b"a"), field(tag, b"b")
            rec = ((), sig, bytes(16), 0, len(a))
            self.assertEqual(safe.review_overlap(a, rec, b, rec)["priority_hint"], expected)

    def test_standard_pc_build_uses_exact_universal_plugin(self):
        from argparse import Namespace
        phase = safe.phase54
        args = Namespace(action="build", platform="pc", from_phase53=self.root,
                         data=self.root, baseline=self.root)
        expected = safe.strip(self.esp)
        report = dict(overrides_verified=1, approved_game_field_edits=103,
                      table_entries={}, gallery={"typefaces": []})
        out = self.root / "out"
        with (patch.object(phase, "import_phase53", return_value=(self.esp, self.ba2)),
              patch.object(phase.phase53, "ESP_B", sha(self.esp)),
              patch.object(phase, "shared_interface", return_value=self.ba2),
              patch.object(phase.phase542_fonts, "pc_documents_and_perks", return_value=self.ba2),
              patch.object(phase.phase53_readback, "audit", return_value=report)):
            with self.assertRaisesRegex(ValueError, "universal Base"):
                phase.run(args, out)
            self.assertFalse(out.exists())
            with patch.object(phase, "SAFE_ESP_SHA", sha(expected)):
                phase.run(args, out)
                args.action, args.from_phase53 = "verify", None
                phase.run(args, out)
        self.assertEqual((out / "pc/Data" / ww.BASE_ESP).read_bytes(), expected)
