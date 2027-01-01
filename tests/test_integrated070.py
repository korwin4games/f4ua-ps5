"""Integrated candidate checks with synthetic plugins, SWFs and three Wasteland tables."""
import argparse
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import integrated070 as c, phase4326, phase54
from test_phase42 import group
from test_phase4_audit import field, record, master
from tools import perk070_audit as ranks
from test_ps4_diagnostics import archive, records, d
from test_phase4326 import archive as workshop


def plugin():
    groups = []
    for i, sig in enumerate((b"PERK", b"SPEL")):
        rows = [record(sig, 0, key, field(b"EDID", name.encode() + b"\0"))
                for key, (kind, name) in c.DELEGATE.items() if kind == sig]
        rows.append(record(sig, 0, 100+i, field(b"EDID", b"Keep\0")))
        groups.append(group(sig, *rows))
    return c.header(46) + b"".join(groups)


class Integrated(unittest.TestCase):
    def setUp(self):
        self.esp = plugin()
        self.pc, self.ps = [c.ua.combine(archive(ps), [(c.ua.OWNER, workshop(), 619)]) for ps in (False, True)]
        for ctx in (patch.object(phase54, "SAFE_ESP_SHA", c.sha(self.esp)),
                    patch.object(c, "PC", c.sha(self.pc)), patch.object(c, "PS", c.sha(self.ps))):
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_exact_delegation(self):
        self.assertEqual(sum(sig == b"PERK" for sig, _ in c.DELEGATE.values()), 39)
        self.assertEqual({v for sig, v in c.DELEGATE.values() if sig == b"SPEL"},
                         {"AbPerkNightPerson", "AbPerkActionBoyGirl", "PerkRadResist"})
        self.assertTrue(d.CHAINS.keys() <= c.DELEGATE.keys())
        result = c.plugin(self.esp)
        self.assertTrue(result.startswith(c.header(4)))
        self.assertEqual(records(result), {k: v for k, v in records(self.esp).items() if k in (100, 101)})

    def test_identity_drift(self):
        bad = self.esp.replace(b"Scrapper01", b"Scrapper00")
        with patch.object(phase54, "SAFE_ESP_SHA", c.sha(bad)), self.assertRaisesRegex(ValueError, "identity"):
            c.plugin(bad)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            c.plugin(self.esp + b"!")
        with self.assertRaises(ValueError):
            c.archive(self.ps)
        with self.assertRaises(ValueError):
            c.archive(self.pc + b"!")

    def test_only_two_movie_changes(self):
        for ps, blob in enumerate((self.pc, self.ps)):
            original = c.ua.decode(blob)[1]
            result = c.ua.decode(c.archive(blob, ps))[1]
            self.assertEqual(original.keys() - result.keys(), {c.LOAD})
            self.assertEqual([k for k in result if original[k] != result[k]], [c.sub.HUD])
            hud = c.ui_swf.movie_data(result[c.sub.HUD])
            self.assertEqual(hud.count(c.STRONG), 2)
            self.assertEqual(hud.replace(c.STRONG, c.sub.OUTLINE), c.ui_swf.movie_data(original[c.sub.HUD]))
            with self.assertRaises(ValueError):
                c.glow(result[c.sub.HUD], c.sub.OUTLINE, c.STRONG)

    def test_package_and_readback(self):
        with tempfile.TemporaryDirectory() as root, patch.object(phase54, "ROOT", Path(root)), \
                patch.object(phase54, "build_xbox_archive", side_effect=lambda blob, _: blob):
            base = Path(root) / "build" / "input"
            base.mkdir(parents=True)
            for name, data in ((phase54.PLUGIN, self.esp), (phase54.ARCHIVE, self.pc),
                               (phase54.PLAYSTATION_ARCHIVE, self.ps)):
                (base / name).write_bytes(data)
            args = argparse.Namespace(integrated=True, base=base, dlc=None, platform="all", run="one",
                                      action="build", archive2=base / "Archive2.exe")
            phase4326.run(args)
            with self.assertRaises(ValueError):
                phase4326.run(args)
            args.action = "verify"
            phase4326.run(args)
            dest = base.parent / "phase4/candidate070-one"
            self.assertEqual(len(json.loads((dest / "manifest.json").read_text())["delegated"]), 42)
            payload = c.pc_payload(self.esp, self.pc)
            with zipfile.ZipFile(io.BytesIO(next((dest / "pc").glob("*.zip")).read_bytes())) as package:
                self.assertEqual({n: package.read(n) for n in package.namelist()}, payload)
            for name, data in payload.items():
                self.assertEqual((dest / "ck/Data" / name).read_bytes(), data)
            (dest / "ck/Data" / phase54.PLUGIN).write_bytes(self.esp)
            with self.assertRaises(ValueError):
                phase4326.run(args)

    def test_rank_links_use_local_master_index(self):
        self.assertEqual(len(ranks.NEXT), 15)
        for owner in (ranks.COAST, ranks.NUKA):
            rows = []
            for key, (source, local) in ranks.NEXT.items():
                if source != owner:
                    continue
                ref = 0x02000000 | local
                name = c.DELEGATE[key][1].encode()
                rows.append(record(b"PERK", 0, key, field(b"EDID", name + b"\0")
                                   + field(b"NNAM", ref.to_bytes(4, "little"))))
                rows.append(record(b"PERK", 0, ref, b""))
            deps = ["Fallout4.esm", "DLCRobot.esm"]
            self.assertEqual(len(ranks.inspect(master(deps, rows), owner)), len(rows)//2)
            with self.assertRaisesRegex(ValueError, "NNAM"):
                ranks.inspect(master(deps[:1], rows), owner)
            with self.assertRaisesRegex(ValueError, "missing"):
                ranks.inspect(master(deps, rows[:-1]), owner)
