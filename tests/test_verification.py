"""Offline synthetic coverage for the private verification registry."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_perk_archives import base_archive, sample_tables
from tools import verification as qa, perk_archives, project_build


class Registry(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.build = self.root / "build"
        self.folder = self.build / "evidence"
        self.folder.mkdir(parents=True)
        self.path = self.folder / qa.REGISTRY
        self.env = dict(platform="steam", game_version="1", runtime="full", language="en",
                        device="keyboard", resolution="1600x900", setup_sha256="1"*64)
        self.groups = {**qa.BASE, **qa.FULL}
        self.proof = self.folder / "pass.txt"
        self.proof.write_text("test evidence")
        self.before = {"esp": "1"*64, "archive": "2"*64, "interface/hudmenu.swf": "3"*64}
        self.after = {**self.before, "archive": "4"*64, "strings/dlcnukaworld_en.strings": "5"*64}

    def save(self, status="PASS", keys=None, proof="pass.txt"):
        batch = {k: {"status": status, "evidence": [proof]} for k in (keys or self.groups)}
        qa.record(self.path, qa.history(self.path), "older", self.env, self.before, self.groups, "a"*40, batch)

    def plan(self, mode="delta", current=None, baseline=None, env=None):
        return {r["scenario"]: r["action"] for r in qa.decide(
            self.folder, qa.history(self.path), env or self.env, current or self.after, self.groups, mode, baseline)}

    def test_no_evidence_never_counts_as_pass(self):
        self.assertEqual(set(self.plan().values()), {"RUN"})
        actions = self.plan(baseline=self.before)
        self.assertEqual(actions["vault111_new_game"], "PENDING")
        self.assertEqual(actions["perk_text_112"], "RUN")
        self.assertNotIn("INHERIT", actions.values())

    def test_delta(self):
        self.save()
        result = self.plan()
        for key in (*qa.ALWAYS, "boot_mount", "perk_text_112", "rank_navigation", "emitter_requirements"):
            self.assertEqual(result[key], "RUN")
        for key in ("emitter_capture_release_reload", "vault111_checkpoint", "workshop_37",
                    "pipboy_acquire_reload", "subtitles_flash", "production_conveyor"):
            self.assertEqual(result[key], "INHERIT")
        self.assertEqual(self.plan(current=self.before)["perk_text_112"], "INHERIT")
        self.assertEqual(self.plan(current=self.after, baseline=self.before)["subtitles_flash"], "INHERIT")

    def test_hud_changed_or_removed(self):
        self.save()
        for hud in ({}, {"interface/hudmenu.swf": "9"*64}):
            current = {"esp": "1"*64, "archive": "4"*64, **hud}
            self.assertEqual(self.plan(current=current)["subtitles_flash"], "RUN")
            self.assertEqual(self.plan(current=current)["books"], "INHERIT")

    def test_unknown_resources_and_plugin_drift(self):
        self.save()
        for name in ("esp", "interface/fontconfig.txt", "unknown/file", "strings/fallout4_en.dlstrings"):
            self.assertEqual(set(self.plan(current={**self.after, name: "f"*64}).values()), {"RUN"})

    def test_newer_failure_and_partial_block_older_pass(self):
        self.save()
        for status in ("FAIL", "PARTIAL", "NOT VERIFIED"):
            self.save(status, ["vault111_new_game"])
            result = self.plan(baseline=self.before)
            self.assertEqual(result["vault111_new_game"], "RUN")
            self.assertEqual(result["vault111_checkpoint"], "INHERIT")

    def test_environment(self):
        self.save()
        for key in self.env:
            env = {**self.env, key: "changed"}
            self.assertEqual(set(self.plan(env=env, baseline=self.before).values()), {"RUN"})

    def test_regression_release(self):
        self.save()
        self.assertEqual(self.plan("regression")["vault111_checkpoint"], "RUN")
        self.assertEqual(self.plan("regression")["books"], "INHERIT")
        self.assertEqual(set(self.plan("release").values()), {"RUN"})

    def test_proof_rechecked_and_traversal(self):
        self.save()
        self.proof.write_text("different")
        self.assertEqual(set(self.plan().values()), {"RUN"})
        self.proof.unlink()
        self.assertEqual(set(self.plan().values()), {"RUN"})
        before = self.path.read_bytes()
        for name in ("../oops", "/file", "D:\\other", qa.REGISTRY):
            with self.assertRaises(ValueError):
                self.save(proof=name)
        self.assertEqual(before, self.path.read_bytes())

    def test_invalid_input_not_overwritten(self):
        self.path.write_bytes(b"{")
        with self.assertRaises(ValueError):
            self.save()
        self.assertEqual(self.path.read_bytes(), b"{")
        with self.assertRaises(ValueError):
            qa.context({**self.env, "platform": "ps"})
        with self.assertRaises(ValueError):
            qa.snapshot(self.build, "../x", self.env)

    def test_package_and_commands(self):
        original = base_archive()
        after = perk_archives.append(original, {owner: sample_tables(b"New") for owner in perk_archives.OWNERS})
        for run, archive in (("rc1", original), ("rc2", after)):
            folder = self.build / "phase4" / run
            data = folder / "ck/Data"
            data.mkdir(parents=True)
            pins = {}
            for name, blob in ((qa.pkg.PLUGIN, b"plugin"), (qa.pkg.ARCHIVE, archive)):
                (data / name).write_bytes(blob)
                pins["ck/Data/" + name] = qa.sha(blob)
            (folder / "manifest.json").write_text(json.dumps({"sha256": pins}))
        env, results = self.root / "context.json", self.root / "results.json"
        env.write_text(json.dumps(self.env))
        results.write_text(json.dumps({"subtitles_flash": {"status": "PASS", "evidence": ["pass.txt"]}}))
        with patch.object(qa.pkg, "ROOT", self.root):
            for args in (["record", "--package", "rc1", "--results", str(results), "--commit", "1"*40],
                         ["plan", "--package", "rc2", "--baseline", "rc1", "--mode", "delta"]):
                with patch("sys.argv", ["verification", *args, "--context", str(env)]), redirect_stdout(io.StringIO()) as out:
                    qa.main()
            plan = {x["scenario"]: x["action"] for x in json.loads(out.getvalue())}
            self.assertEqual(plan["subtitles_flash"], "INHERIT")
            self.assertEqual(plan["perk_text_112"], "RUN")
            self.assertEqual(plan["vault111_new_game"], "PENDING")
            (data / qa.pkg.ARCHIVE).write_bytes(original)
            with self.assertRaisesRegex(ValueError, "manifest"):
                qa.snapshot(self.build, "rc2", self.env)

    def test_focused_platforms_and_dlc(self):
        for platform in ("ps4", "ps4-on-ps5", "ps5", "steam", "xbox-x", "xbox-s"):
            ps4 = platform in ("ps4", "ps4-on-ps5")
            vanilla = {**self.env, "platform": platform, "runtime": "vanilla"}
            self.assertEqual(set(self.plan("focused", env=vanilla)) - set(qa.ALWAYS),
                             {"vault111_new_game"} if ps4 else set())
            env = {**self.env, "platform": platform, "dlcs": "DLCCoast.esm"}
            perks = {"rank_navigation", "scrapper_purchase", "action_boy_purchase",
                     "action_girl_purchase"} if ps4 else set()
            self.assertEqual(set(self.plan("focused", env=env)) - set(qa.ALWAYS), perks)
            env["dlcs"] += ", DLCworkshop01.esm"
            self.assertEqual(set(self.plan("focused", env=env)) - set(qa.ALWAYS),
                             perks | {"workshop_37", "emitter_requirements"})

    def test_focused_does_not_guess_or_replay(self):
        with self.assertRaisesRegex(ValueError, "dlcs"):
            self.plan("focused")
        self.env["dlcs"] = "DLCworkshop01.esm"
        self.assertEqual(self.plan("focused", baseline=self.before)["workshop_37"], "RUN")
        self.save()
        self.assertEqual(self.plan("focused", current=self.before),
                         {"workshop_37": "INHERIT", "emitter_requirements": "INHERIT"})
        plan = self.plan("focused")
        self.assertEqual(plan["workshop_37"], "INHERIT")
        self.assertEqual(plan["emitter_requirements"], "RUN")
        self.assertNotIn("automated_tests", plan)
        self.assertIn("rollback_each_launch", plan)

    def test_legacy_setup_digest_preserves_completed_workshop(self):
        self.save()
        env = {**self.env, "dlcs": "DLCworkshop01.esm"}
        self.assertEqual(self.plan("focused", env=env, current=self.before)["workshop_37"], "INHERIT")
        env["setup_sha256"] = "b"*64
        self.assertEqual(self.plan("focused", env=env, current=self.before)["workshop_37"], "RUN")

    def test_launcher(self):
        with patch.object(project_build.subprocess, "run") as call:
            call.return_value.returncode = 4
            self.assertEqual(project_build.launch(["qa", "plan"]), 4)
            self.assertIn("tools.verification", call.call_args.args[0])
