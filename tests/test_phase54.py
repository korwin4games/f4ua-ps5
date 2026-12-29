import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import call, patch
import zipfile

from tools import base_port, enclave_weapon_paint, phase52, phase53, phase54
from tools.base_assets import UI, ui_lines
from tools.base_menus import MAIN, uint30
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
                first = phase54.products(target, b"plugin", b"archive", playstation=b"PS archive")
                phase54.write_products(dest, first, shared)
                again = phase54.products(target, b"plugin", b"archive", playstation=b"PS archive")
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
            with patch.object(phase54, "SAFE_ESP_SHA", sha(b"p")), patch.object(phase54, "GENERAL_SHA", sha(b"a")):
                with self.assertRaisesRegex(ValueError, "manifest.json"):
                    phase54.run(args, out)
            self.assertEqual(list(dest.iterdir()), [])

    @unittest.skipUnless(os.name == "nt", "root Windows launcher")
    def test_platform_actions_reject_unknown_targets(self):
        env = {**os.environ, "F4UA_PYTHON": sys.executable}
        for action in ([], ["verify"], ["build"]):
            result = subprocess.run([str(phase54.ROOT / "install.cmd"), *action, "--platform", "invalid"],
                                    capture_output=True, env=env)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"invalid choice", result.stderr)


class CreationStaging(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.out = Path(temporary.name) / "build"
        self.data = Path(temporary.name) / "game Data"
        self.data.mkdir()
        self.expected = {PLUGIN: b"plugin", ARCHIVE: b"general", PLAYSTATION_ARCHIVE: b"PS archive",
                         phase54.XBOX_ARCHIVE: b"xbox"}
        for target, names in phase54.NAMES.items():
            files = phase54.products(target, self.expected[PLUGIN], self.expected[names[1]],
                                     playstation=self.expected[PLAYSTATION_ARCHIVE])
            phase54.write_products(self.out / target, files, {})
        self.args = argparse.Namespace(action="install", platform="all", install_to=None, profile=None,
                                       data=self.data, baseline=Path("baseline"))
        self.audit = self.patch(phase54.phase53_readback, "audit", return_value={
            "overrides_verified": 0, "approved_game_field_edits": 0, "table_entries": {}, "gallery": {"typefaces": []}})
        self.profile = self.patch(phase54.pc_profile, "configure")
        self.patch(phase54, "BUILD", self.out)
        self.patch(phase54, "SAFE_ESP_SHA", sha(b"plugin"))
        self.patch(phase54, "GENERAL_SHA", sha(b"general"))
        self.patch(phase54, "PLAYSTATION_SHA", sha(b"PS archive"))
        self.patch(phase54, "XBOX_SHA", sha(b"xbox"))

    def patch(self, obj, name, *args, **kwargs):
        patcher = patch.object(obj, name, *args, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_all_stages_four_verified_files_once_and_preserves_profile(self):
        phase54.run(self.args, self.out)
        self.assertEqual(self.audit.call_args_list, [
            call(self.out / target / "Data", self.data, self.args.baseline,
                 archive_name=PLAYSTATION_ARCHIVE if target == "ps5" else names[1], universal=True)
            for target, names in phase54.NAMES.items()])
        phase54.run(self.args, self.out)
        self.profile.assert_not_called()
        self.assertEqual({p.name: p.read_bytes() for p in self.data.iterdir()}, self.expected)
        snapshot, = (self.out / "phase54-backups").glob("before-*/install.json")
        self.assertEqual(json.loads(snapshot.read_bytes())["installed"],
                         {name: sha(blob) for name, blob in self.expected.items()})

    def test_bad_last_package_or_unknown_destination_leaves_all_files_intact(self):
        xbox = self.data / phase54.XBOX_ARCHIVE
        xbox.write_bytes(b"unrecognized Xbox archive")
        with self.assertRaisesRegex(ValueError, "Different file"):
            phase54.run(self.args, self.out)
        (self.out / "xbox/manifest.json").write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "manifest.json"):
            phase54.run(self.args, self.out)
        self.profile.assert_not_called()
        self.assertEqual({p.name: p.read_bytes() for p in self.data.iterdir()}, {xbox.name: b"unrecognized Xbox archive"})
        self.assertFalse((self.out / "phase54-backups").exists())

    def test_failed_xbox_write_rolls_back_created_and_replaced_files(self):
        (self.data / ARCHIVE).write_bytes(b"previous")
        original = base_port.install_new

        def locked(path, blob):
            if path.name == phase54.XBOX_ARCHIVE:
                raise PermissionError("Xbox archive in use")
            original(path, blob)

        with patch.dict(base_port.KNOWN_INSTALLS, {ARCHIVE: {sha(b"previous")}}):
            with patch.object(base_port, "install_new", side_effect=locked), self.assertRaises(PermissionError):
                phase54.run(self.args, self.out)
            self.assertEqual({p.name: p.read_bytes() for p in self.data.iterdir()}, {ARCHIVE: b"previous"})
            phase54.run(self.args, self.out)
        self.assertEqual({p.name: p.read_bytes() for p in self.data.iterdir()}, self.expected)
        self.profile.assert_not_called()

    def test_pc_profile_failure_rolls_back_payload_and_keeps_existing_files(self):
        self.args.platform = "pc"
        self.args.profile = self.data.parent / "profile"
        (self.data / ARCHIVE).write_bytes(b"previous")
        (self.data / PLAYSTATION_ARCHIVE).write_bytes(b"unrelated PS5")
        self.profile.side_effect = ValueError("invalid profile")
        with patch.dict(base_port.KNOWN_INSTALLS, {ARCHIVE: {sha(b"previous")}}):
            with self.assertRaisesRegex(ValueError, "invalid profile"):
                phase54.run(self.args, self.out)
            self.assertEqual({p.name: p.read_bytes() for p in self.data.iterdir()},
                             {ARCHIVE: b"previous", PLAYSTATION_ARCHIVE: b"unrelated PS5"})
            self.profile.side_effect = None
            phase54.run(self.args, self.out)
        self.assertEqual((self.data / PLUGIN).read_bytes(), b"plugin")
        self.assertEqual((self.data / ARCHIVE).read_bytes(), b"general")
        self.assertEqual((self.data / PLAYSTATION_ARCHIVE).read_bytes(), b"unrelated PS5")

    def test_pc_profile_failure_on_identical_reinstall_preserves_payload(self):
        self.args.platform = "pc"
        self.args.profile = self.data.parent / "profile"
        phase54.run(self.args, self.out)
        self.profile.side_effect = PermissionError("profile in use")
        with self.assertRaisesRegex(PermissionError, "profile in use"):
            phase54.run(self.args, self.out)
        self.assertEqual({p.name: p.read_bytes() for p in self.data.iterdir()},
                         {PLUGIN: b"plugin", ARCHIVE: b"general"})
        self.assertEqual(self.profile.call_count, 2)
        snapshot, = (self.out / "phase54-backups").glob("before-*/install.json")
        self.assertTrue(snapshot.is_file())

    def test_pc_profile_step_runs_under_data_lock(self):
        self.args.platform = "pc"
        self.args.profile = self.data.parent / "profile"

        def check_lock(profile):
            with self.assertRaisesRegex(ValueError, "Installation lock"):
                install_payload({PLUGIN: b"plugin"}, self.data)

        self.profile.side_effect = check_lock
        phase54.run(self.args, self.out)
        self.profile.assert_called_once_with(self.args.profile)
        self.assertFalse((self.data / ".f4ua-install.lock").exists())


@unittest.skipUnless(os.getenv("F4UA_DATA") and os.getenv("F4UA_FONT_DIR"), "requires pinned private inputs")
class PlatformInterface(unittest.TestCase):
    def test_native_xbox_build_is_deterministic_and_preserves_every_member(self):
        data = Path(os.environ["F4UA_DATA"])
        tool = Path(os.getenv("F4UA_ARCHIVE2", data.parent / "Tools/Archive2/Archive2.exe"))
        if not tool.is_file():
            self.skipTest("requires the installed Fallout 4 Creation Kit")
        baseline, font = phase53.defaults()
        rendered = phase53.generate(data, Path(os.getenv("F4UA_PHASE511", baseline)),
                                    Path(os.getenv("F4UA_FONT_DIR", font)), os.getenv("F4UA_JAVA", "java"))
        general = phase54.shared_interface(rendered[ARCHIVE], data)
        general = phase54.phase542_fonts.pc_documents_and_perks(general)
        xbox = phase54.build_xbox_archive(general, tool)
        self.assertEqual(xbox[:12], b"BTDX\x08\0\0\0GNRL")
        self.assertEqual(sha(xbox), phase54.XBOX_SHA)
        self.assertEqual(phase54.build_xbox_archive(general, tool), xbox)
        self.assertEqual(phase52.members(io.BytesIO(xbox)), phase52.members(io.BytesIO(general)))

    def test_platform_captions_binding_identifiers_and_input_constructor(self):
        data = Path(os.environ["F4UA_DATA"])
        baseline, font = phase53.defaults()
        rendered = phase53.generate(data, Path(os.getenv("F4UA_PHASE511", baseline)),
                                    Path(os.getenv("F4UA_FONT_DIR", font)), os.getenv("F4UA_JAVA", "java"))
        before = phase52.members(io.BytesIO(rendered[ARCHIVE]))
        overlay = phase52.members(io.BytesIO(phase54.shared_interface(rendered[ARCHIVE], data)))
        paint, _ = enclave_weapon_paint.localized_tables(data)
        self.assertEqual(overlay.keys(), before.keys() | paint.keys())
        self.assertEqual({n: overlay[n] for n in paint}, paint)
        self.assertEqual({n for n in before if overlay[n] != before[n]},
                         {UI, MAIN, b"interface/hudmenu.swf", b"interface/fonts_en.swf", b"interface/pipboymenu.swf",
                          b"interface/containermenu.swf", b"interface/bartermenu.swf", b"interface/examinemenu.swf"})
        old_title = ui_lines(before[UI])[1]["$CREATION CLUB NEWS"]
        self.assertEqual(movie_data(before[MAIN]).count(old_title.encode()), 1)
        self.assertIn(phase54.NEWS_HEADING.encode(), movie_data(overlay[MAIN]))
        self.assertNotIn(old_title.encode(), movie_data(overlay[MAIN]))
        with (data / "Fallout4 - Interface.ba2").open("rb") as stream:
            rows = {r[0]: r for r in phase52.ba2_directory(stream)}
            stock = phase52.extract(stream, rows[MAIN])
            en = ui_lines(phase52.extract(stream, rows[UI]))[1]
        ua = ui_lines(overlay[UI])[1]
        self.assertEqual(ua["$CREATION CLUB NEWS"], "Оновлення Fallout 4")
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

        # Read back the actual caption operands at the setters/fields. Merely
        # finding a translation elsewhere in a movie missed the reported leaks.
        def check_pairs(movie, index, pairs):
            code = next(c for i, _, _, _, c, _ in movie.bodies() if i == index)
            for source, translated in pairs:
                for value in (source, translated):
                    self.assertIn(b"\x2c" + uint30(movie.strings.index(value)), code, (index, value))

        stats = [(en[k], ua[k]) for k in ("$dmg", "$dr", "$ROF", "$rng", "$acc", "$wt", "$val")]
        for stem, standard, multi in (("containermenu", 290, 544), ("bartermenu", 294, 548),
                                      ("examinemenu", 331, 641)):
            path = f"interface/{stem}.swf".encode()
            movie = abc(overlay[path])
            for index in (standard, multi):
                check_pairs(movie, index, stats)
            if stem == "examinemenu":
                check_pairs(movie, 191, [("EXIT", ua["$EXIT"])])
                check_pairs(movie, 731, [("MODS", ua["$MOD SLOTS"])])
            else:
                header, sort = (194, 611) if stem == "containermenu" else (198, 615)
                check_pairs(movie, header, [(ua[k[:-4]] + "Mine", ua[k]) for k in ua if k.endswith("Mine")])
                check_pairs(movie, sort, [(en[k], ua[k]) for k in ua if k.startswith("$SORT")])
            old_movie = abc(before[path])
            for token in ("$dmg", "$dr", "PSN_A", "Xenon_A", "Mods" if stem == "examinemenu" else "Mine"):
                self.assertEqual(movie.strings[old_movie.strings.index(token)], token)

        hud = abc(overlay[b"interface/hudmenu.swf"])
        check_pairs(hud, 91, [(en[k], ua[k]) for k in ("$CRAFT", "$WORKSHOP", "$TAKE")])
        first_listener = abc(before[b"interface/hudmenu.swf"]).layout()[1][0]
        check_pairs(hud, first_listener, [("HP", ua["$HP"])])
        check_pairs(hud, first_listener + 1, zip("NSEW", ("Пн", "Пд", "Сх", "Зх")))
        rollover = first_listener + 2
        check_pairs(hud, rollover, [("Commonwealth", "Співдружність"), ("COMMONWEALTH", "СПІВДРУЖНІСТЬ")])
        bodies = {i: code for i, _, _, _, code, _ in hud.bodies()}
        constructor = hud.layout()[2][hud.qname("RolloverWidget")][0]
        self.assertIn(b"\x40" + uint30(rollover), bodies[constructor])
        self.assertIn(b"\x66" + uint30(hud.qname("RolloverName_tf")), bodies[rollover])
