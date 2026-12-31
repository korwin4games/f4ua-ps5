import argparse
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import vault111_audit, base_assets, phase4326, phase54, project_build, unified_archive as ua
from tools.phase12_inputs import sha
from test_phase4326 import archive
from test_phase42 import group, plugin, simple


def base(data):
    name = b"interface/hudmenu.swf"
    return base_assets.pack(io.BytesIO(), [], {name: data}, extra_headers=[(name, bytes(36))])


class UnifiedTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.args = argparse.Namespace(action="build", platform="pc", unified=True, run="test",
                                       base=self.root / "build/phase54", dlc=self.root / "build/artifacts/dlc",
                                       archive2=self.root / "Archive2.exe")
        self.out = self.root / "build/phase4/unified070-test"
        self.args.dlc.mkdir(parents=True)
        self.module = archive()
        self.general, self.ps = base(b"pc"), base(b"ps")
        self.esp = plugin(["Fallout4.esm"], flags=0)
        for label in ("pc", "ps5"):
            folder = self.args.base / label / "Data"
            folder.mkdir(parents=True)
            (folder / phase54.ARCHIVE).write_bytes(self.general)
            (folder / phase54.PLUGIN).write_bytes(self.esp)
        (folder / phase54.PLAYSTATION_ARCHIVE).write_bytes(self.ps)
        (self.args.dlc / ua.DLC_ARCHIVE).write_bytes(self.module)
        for ctx in (patch.multiple(phase54, ROOT=self.root, GENERAL_SHA=sha(self.general),
                                   PLAYSTATION_SHA=sha(self.ps), SAFE_ESP_SHA=sha(self.esp)),
                    patch.object(ua, "WW_SHA", sha(self.module))):
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_single_plugin_zip_and_readback(self):
        phase4326.run(self.args)
        report = json.loads((self.out / "manifest.json").read_bytes())
        self.assertEqual(report["masters"], ["Fallout4.esm"])
        self.assertEqual(sum(report["tables"].values()), 619)
        self.assertEqual(report["members"], {"pc": 4})
        data = self.out / "ck/Data"
        self.assertEqual({p.name for p in data.iterdir()}, set(phase54.NAMES["pc"]))
        with zipfile.ZipFile(next((self.out / "pc").glob("*.zip"))) as z:
            self.assertEqual(z.namelist(), list(phase54.NAMES["pc"]))
            self.assertEqual(z.read(phase54.PLUGIN), self.esp)
            self.assertEqual(ua.decode(z.read(phase54.ARCHIVE))[1],
                             {**ua.decode(self.general)[1], **ua.decode(self.module)[1]})
        self.assertRaisesRegex(ValueError, "already exists", phase4326.run, self.args)
        self.args.action = "verify"
        phase4326.run(self.args)
        (data / "F4UAWasteland.esp").touch()
        self.assertRaisesRegex(ValueError, "unexpected", phase4326.run, self.args)

    def test_platform_specific_base_and_pc_parity(self):
        pc = ua.products(self.args.base, self.args.dlc, "pc", None)
        self.args.platform = "all"
        with patch.object(phase54, "build_xbox_archive", side_effect=lambda blob, _: blob):
            phase4326.run(self.args)
            self.args.action = "verify"
            phase4326.run(self.args)
        data = self.out / "ck/Data"
        self.assertEqual(len(list(data.iterdir())), 4)
        self.assertEqual((data / phase54.ARCHIVE).read_bytes(), pc["ck/Data/" + phase54.ARCHIVE])
        self.assertEqual(ua.decode((data / phase54.PLAYSTATION_ARCHIVE).read_bytes())[1],
                         {**ua.decode(self.ps)[1], **ua.decode(self.module)[1]})

    def test_bad_xbox(self):
        self.args.platform = "all"
        with patch.object(phase54, "build_xbox_archive", return_value=self.general):
            self.assertRaisesRegex(ValueError, "Xbox", phase4326.run, self.args)
        self.assertFalse(self.out.exists())

    def test_no_collisions_or_extra_tables(self):
        for incoming, count in ((archive(extra=True), 619), (self.module, 618), (self.general, 619)):
            self.assertRaises(ValueError, ua.combine, self.general, [(ua.OWNER, incoming, count)])
        self.assertRaisesRegex(ValueError, "collision", ua.combine, self.module, [(ua.OWNER, self.module, 619)])

    def test_bad_inputs_fail_before_output(self):
        for path in (self.args.base / "pc/Data" / phase54.PLUGIN, self.args.base / "pc/Data" / phase54.ARCHIVE,
                     self.args.dlc / ua.DLC_ARCHIVE):
            saved = path.read_bytes()
            path.write_bytes(b"bad")
            self.assertRaises(ValueError, phase4326.run, self.args)
            self.assertFalse(self.out.exists())
            path.write_bytes(saved)

    def test_reject_extra_master_or_prologue_overrides(self):
        quest = ua.base_plugin.MQ101
        deps = ["Fallout4.esm"]
        for esp in (plugin(deps + [ua.OWNER], flags=0),
                    plugin(deps, group(b"QUST", simple(b"QUST", quest, 1)), flags=0),
                    plugin(deps, group(b"QUST", group(b"DIAL", simple(b"DIAL", 42, 1),
                           detail=struct.pack("<II8x", quest, 10))), flags=0)):
            self.assertRaises(ValueError, ua.verify_base, esp)

    def test_prologue_audit_scope_and_delta(self):
        quest = ua.base_plugin.MQ101
        data = plugin([], group(b"QUST", simple(b"QUST", quest, 7), simple(b"QUST", 42, 2),
                      group(b"DIAL", simple(b"DIAL", 43, 8), detail=struct.pack("<II8x", quest, 10))))
        self.assertEqual([(row[1], row[-1]) for row in vault111_audit.references(data)], [(quest, 7), (43, 8)])
        self.assertEqual(list(vault111_audit.compare(self.general, self.ps)), ["interface/hudmenu.swf"])
        unified = ua.wasteland(self.general, self.module)
        self.assertEqual(len(vault111_audit.compare(self.general, unified)), 3)

    def test_launcher(self):
        with patch.object(project_build.subprocess, "run") as call:
            call.return_value.returncode = 3
            self.assertEqual(project_build.launch(["unified070", "verify"]), 3)
            self.assertEqual(call.call_args.args[0][1:], ["-m", "tools.phase4326", "--unified", "verify"])
