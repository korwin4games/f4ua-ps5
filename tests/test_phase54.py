import argparse
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import phase52, phase53, phase54
from tools.base_assets import UI, ui_lines
from tools.base_menus import MAIN
from tools.base_port import ARCHIVE, PLAYSTATION_ARCHIVE, PLUGIN, install_payload
from tools.phase12_inputs import sha
from tools.ui_abc import MovieABC
from tools.ui_swf import movie_data, rect_end, tags


class PlatformPackages(unittest.TestCase):
    def test_layout_determinism_and_strict_readback(self):
        targets = {"pc": (PLUGIN, ARCHIVE), "ps5": (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE),
                   "xbox": (PLUGIN, "F4UABase - Main_xbox.ba2")}
        with tempfile.TemporaryDirectory() as tmp:
            shared = {}
            for target, names in targets.items():
                dest = Path(tmp) / target
                first = phase54.products(target, b"plugin", b"archive")
                phase54.write_products(dest, first, shared)
                again = phase54.products(target, b"plugin", b"archive")
                self.assertEqual(first, again)
                phase54.write_products(dest, again, shared)
                phase54.verify_products(dest, first)
                self.assertEqual({p.name for p in (dest / "Data").iterdir()}, set(names))
                if target == "pc":
                    with zipfile.ZipFile(dest / phase54.ZIP) as package:
                        self.assertEqual(package.namelist(), list(names))
                        self.assertEqual(package.read(ARCHIVE), b"archive")
                        self.assertIsNone(package.testzip())
                    (dest / phase54.ZIP).write_bytes(b"corrupt")
                    with self.assertRaisesRegex(ValueError, "readback"):
                        phase54.verify_products(dest, first)
                else:
                    (dest / "Data" / "stray.ini").touch()
                    with self.assertRaisesRegex(ValueError, "Unexpected"):
                        phase54.verify_products(dest, first)

    def test_installer_only_touches_selected_names_and_refuses_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            (data / PLAYSTATION_ARCHIVE).write_bytes(b"previous PS5 file")
            for target in ("pc", "xbox"):
                payload = {n: n.encode() for n in phase54.NAMES[target]}
                install_payload(payload, data)
                install_payload(payload, data)
                for name, blob in payload.items():
                    self.assertEqual((data / name).read_bytes(), blob)
                self.assertEqual((data / PLAYSTATION_ARCHIVE).read_bytes(), b"previous PS5 file")
            xbox = data / phase54.XBOX_ARCHIVE
            xbox.write_bytes(b"unknown")
            with self.assertRaisesRegex(ValueError, "Different file"):
                install_payload(payload, data)
            self.assertEqual(xbox.read_bytes(), b"unknown")

    def test_corrupt_manifest_prevents_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            dest = out / "game"
            dest.mkdir()
            phase54.write_products(out / "pc", phase54.products("pc", b"p", b"a"), {})
            (out / "pc/manifest.json").write_bytes(b"{}")
            args = argparse.Namespace(action="install", platform="pc", install_to=dest)
            with patch.object(phase53, "ESP_B", sha(b"p")), patch.object(phase54, "GENERAL_SHA", sha(b"a")):
                with self.assertRaisesRegex(ValueError, "manifest.json"):
                    phase54.run(args, out)
            self.assertEqual(list(dest.iterdir()), [])

    @unittest.skipUnless(os.name == "nt", "root Windows launcher")
    def test_platform_route_bypasses_historical_integration_launcher(self):
        env = {**os.environ, "F4UA_PYTHON": sys.executable}
        for script, action in (("install.cmd", []), ("build.cmd", ["verify"])):
            result = subprocess.run([str(phase54.ROOT / script), *action, "--platform", "invalid"],
                                    capture_output=True, env=env)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"invalid choice", result.stderr)


@unittest.skipUnless(os.getenv("F4UA_DATA") and os.getenv("F4UA_FONT_DIR"), "requires pinned private inputs")
class PlatformInterface(unittest.TestCase):
    def test_native_xbox_build_is_deterministic_and_preserves_every_member(self):
        data = Path(os.environ["F4UA_DATA"])
        tool = data.parent / "Tools/Archive2/Archive2.exe"
        if not tool.is_file():
            self.skipTest("requires the installed Fallout 4 Creation Kit")
        baseline, font = phase53.defaults()
        rendered = phase53.generate(data, Path(os.getenv("F4UA_PHASE511", baseline)), font, "java")
        general = phase54.localize_news_heading(rendered[ARCHIVE])
        xbox = phase54.build_xbox_archive(general, tool)
        self.assertEqual(xbox[:12], b"BTDX\x08\0\0\0GNRL")
        self.assertEqual(sha(xbox), phase54.XBOX_SHA)
        self.assertEqual(phase54.build_xbox_archive(general, tool), xbox)
        self.assertEqual(phase52.members(io.BytesIO(xbox)), phase52.members(io.BytesIO(general)))

    def test_platform_captions_binding_identifiers_and_input_constructor(self):
        data = Path(os.environ["F4UA_DATA"])
        baseline, font = phase53.defaults()
        rendered = phase53.generate(data, Path(os.getenv("F4UA_PHASE511", baseline)), font, "java")
        before = phase52.members(io.BytesIO(rendered[ARCHIVE]))
        overlay = phase52.members(io.BytesIO(phase54.localize_news_heading(rendered[ARCHIVE])))
        self.assertEqual(overlay.keys(), before.keys())
        self.assertEqual({n for n in overlay if overlay[n] != before[n]}, {UI, MAIN})
        old_title = ui_lines(before[UI])[1]["$CREATION CLUB NEWS"]
        self.assertEqual(movie_data(before[MAIN]).count(old_title.encode()), 1)
        self.assertIn(phase54.NEWS_HEADING.encode(), movie_data(overlay[MAIN]))
        self.assertNotIn(old_title.encode(), movie_data(overlay[MAIN]))
        with (data / "Fallout4 - Interface.ba2").open("rb") as stream:
            rows = {r[0]: r for r in phase52.ba2_directory(stream)}
            stock = phase52.extract(stream, rows[MAIN])
            en = ui_lines(phase52.extract(stream, rows[UI]))[1]
        ua = ui_lines(overlay[UI])[1]
        self.assertEqual(ua["$CREATION CLUB NEWS"], "Оновлення Fallout UA")
        old_dict = ui_lines(before[UI])[1]
        self.assertEqual({k for k in ua if ua[k] != old_dict[k]}, {"$CREATION CLUB NEWS"})
        for key in ("$Mouse Move", "$Quickload", "$Quicksave", "$StrafeLeft", "$Quit to desktop?",
                    "$Settings_VisualFidelity", "$CreateAcct_BNET_XB1_USER_ERROR",
                    "$LoginError_BNET_XBOX_ONE_USER_ERROR", "$Creations_CC_Content_LoadOrder_Description_PC_XB"):
            self.assertNotEqual(ua[key], en[key], key)
            self.assertRegex(ua[key], "[А-Яа-яІіЇїЄєҐґ]")

        def abc(blob):
            movie = movie_data(blob)
            body, = (b for k, b, _ in tags(movie, rect_end(movie, 0) + 4) if k == 82)
            return MovieABC(body[body.index(0, 4) + 1:])

        old, new = abc(stock), abc(overlay[MAIN])
        keys = {"PCKey", "SecondaryPCKey", "XenonButton", "SecondaryXenonButton"}
        keys.update(s for s in old.strings if s.startswith(("Xenon_", "PSN_")))
        for key in keys:
            self.assertEqual(new.strings[old.strings.index(key)], key)
        constructor, = (v[0] for name, v in old.layout()[2].items()
                        if old.strings[old.names[name][1][1]] == "BSButtonHintData")
        methods = [{i: code for i, _, _, _, code, _ in m.bodies()} for m in (old, new)]
        self.assertEqual(methods[0][constructor], methods[1][constructor])
