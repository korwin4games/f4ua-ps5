import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import phase53, project_build
from tools.project_build import ROOT


class PrivateInputTests(unittest.TestCase):
    def test_incomplete_legacy_build_uses_reviewed_pair_and_cached_font(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp).resolve()
            build = checkout / "build"
            legacy = build / "phase511"
            reviewed = build / "phase511-reviewed"
            cached = build / "phase52-fonts"
            local = checkout / "local/phase52"
            linked = checkout / "local/phase511-worktree/build/phase511"
            for directory in (legacy, reviewed / phase53.MODE_A, linked / phase53.MODE_A, cached, local):
                directory.mkdir(parents=True)
            (legacy / phase53.PLUGIN).write_bytes(b"older plugin")
            (linked / phase53.MODE_A / phase53.PLUGIN).touch()
            (cached / "OFL.txt").touch()
            with patch.object(phase53, "ROOT", checkout), patch.object(phase53, "BUILD", build):
                self.assertEqual(phase53.defaults(), (linked, cached))
                (reviewed / phase53.MODE_A / phase53.PLUGIN).touch()
                self.assertEqual(phase53.defaults(), (reviewed, cached))

                # An invalid selected input must fail, never fall through to another pair.
                (legacy / phase53.MODE_A).mkdir()
                (legacy / phase53.MODE_A / phase53.PLUGIN).write_bytes(b"unrecognized")
                (local / "OFL.txt").touch()
                self.assertEqual(phase53.defaults(), (legacy, local))
                with self.assertRaisesRegex(ValueError, "Unrecognized input"):
                    phase53.inputs(phase53.defaults()[0])

    def test_launcher_passes_font_to_tests_and_preserves_explicit_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp).resolve()
            cached = checkout / "build/phase52-fonts"
            cached.mkdir(parents=True)
            (cached / "OFL.txt").touch()
            for name in ("tools", "tests", "Data"):
                (checkout / name).mkdir()
            configured = {"F4UA_PHASE511": str(checkout / "missing baseline"),
                          "F4UA_FONT_DIR": str(checkout / "custom font")}
            for overrides in ({}, configured):
                env = {"F4UA_DATA": str(checkout / "Data"), **overrides}
                with self.subTest(overrides=overrides), patch.dict(os.environ, env, clear=True), \
                        patch.object(project_build.subprocess, "run") as run, patch("builtins.print"):
                    run.return_value.returncode = 0
                    project_build.main(["--builder", "tools.phase54", "--checkout", str(checkout),
                                        "--install", "--", "--platform", "all"])
                    self.assertEqual(run.call_count, 4)
                    for call in run.call_args_list:
                        child = call.kwargs["env"]
                        self.assertEqual(child["F4UA_FONT_DIR"], overrides.get("F4UA_FONT_DIR", str(cached)))
                        self.assertEqual(child.get("F4UA_PHASE511"), overrides.get("F4UA_PHASE511"))


@unittest.skipUnless(os.name == "nt", "Windows command launcher")
class LauncherTests(unittest.TestCase):
    def test_build_checkout_selection_and_opt_in_install(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp).resolve()
            main = parent / "main checkout"
            other = parent / "other checkout"
            for checkout in (main, other):
                (checkout / "tools").mkdir(parents=True)
                (checkout / "tools/__init__.py").touch()
                (checkout / "tests").mkdir()
                fixture = ("import json, sys\n"
                           "with open('calls', 'a') as f: print(json.dumps(sys.argv[1:]), file=f)\n"
                           "if '--fail-build' in sys.argv: sys.exit(9)\n")
                (checkout / "tools/base_port.py").write_text(fixture)
                (checkout / "tools/alternate.py").write_text(fixture)
                (checkout / "tools/phase53.py").write_text(
                    fixture + "if sys.argv[1] == 'verify' and '--fail-verify' in sys.argv: sys.exit(8)\n")
                (checkout / "tools/phase54.py").write_text(
                    fixture + "import os\nif sys.argv[1] == os.getenv('FAIL_PHASE54_STEP'): sys.exit(12)\n")
                (checkout / "tests/test_gate.py").write_text(
                    "import os, unittest\nclass Gate(unittest.TestCase):\n"
                    "    def test_gate(self):\n"
                    "        with open('calls', 'a') as f: print('[\"tests\"]', file=f)\n"
                    "        self.assertFalse(os.getenv('FAIL_TEST_GATE'))\n")
            script = main / "install.cmd"
            shutil.copyfile(ROOT / script.name, script)
            shutil.copyfile(ROOT / "tools/project_build.py", main / "tools/project_build.py")
            data = parent / "staging Data"
            data.mkdir()
            archive = parent / "F4UA.7z"
            archive.touch()
            env = {**os.environ, "F4UA_PYTHON": sys.executable, "F4UA_ARCHIVE": str(archive),
                   "F4UA_DATA": str(data)}

            def run(checkout, *args, fail_tests=False, fail_step=""):
                calls = checkout / "calls"
                calls.write_text("")
                result = subprocess.run([str(script), *args], cwd=parent, capture_output=True,
                                        env={**env, "FAIL_TEST_GATE": "1" if fail_tests else "",
                                             "FAIL_PHASE54_STEP": fail_step})
                return result.returncode, [json.loads(line) for line in calls.read_text().splitlines()]

            code, steps = run(main, "--builder", "tools.base_port")
            self.assertEqual((code, [s[0] for s in steps]), (0, ["build", "verify", "tests"]))
            self.assertEqual(steps[0][1:], ["--archive", str(archive)])
            code, steps = run(main)
            all_targets = ["--platform", "all"]
            preparation = [["build", *all_targets], ["verify", *all_targets], ["tests"],
                           ["install", *all_targets, "--install-to", str(data)]]
            self.assertEqual((code, steps), (0, preparation))
            self.assertEqual(run(main, fail_step="build"), (12, preparation[:1]))
            self.assertEqual(run(main, fail_step="verify"), (12, preparation[:2]))
            self.assertEqual(run(main, fail_step="install"), (12, preparation))
            self.assertEqual(run(main, "--", "--fail-verify"), (8, [["build", "--fail-verify"], ["verify", "--fail-verify"]]))
            code, steps = run(main, fail_tests=True)
            self.assertNotEqual(code, 0)
            self.assertEqual(steps, preparation[:3])
            selector = ("--checkout", str(other), "--builder", "tools.alternate")
            code, steps = run(other, *selector, "--install", data.name, "--", "--my-option", "two words")
            self.assertEqual((code, [s[0] for s in steps]), (0, ["build", "tests", "install"]))
            self.assertEqual(steps[0][1:], ["--my-option", "two words"])
            self.assertEqual(steps[-1][1:], [*steps[0][1:], "--install-to", str(data)])
            code, steps = run(other, *selector, "--install", data.name, fail_tests=True)
            self.assertNotEqual(code, 0)
            self.assertEqual([s[0] for s in steps], ["build", "tests"])
            self.assertEqual(run(main, "--", "--fail-build")[0], 9)
            self.assertEqual(run(main, "--invalid"), (2, []))

            self.assertEqual(run(main, "phase53"), (0, [["build"], ["verify"]]))
            self.assertEqual(run(main, "phase53", "verify", "--fail-verify"), (8, [["verify", "--fail-verify"]]))

            # An optional historical checkout needs no batch files of its own.
            linked = main / "local/phase53-worktree"
            shutil.copytree(other, linked)
            self.assertEqual(run(main), (0, preparation))
            self.assertEqual(run(main, "build"), (0, [["build", "--platform", "all"]]))
            self.assertEqual(run(main, "verify", "--platform", "xbox"), (0, [["verify", "--platform", "xbox"]]))
            self.assertEqual(run(main, "--platform", "pc"), (0, [["install", "--platform", "pc"]]))
            self.assertEqual(run(main, "verify", fail_step="verify"), (12, [["verify", "--platform", "all"]]))
            self.assertEqual(run(linked, "phase53", "build", "--mode", "terminal-delivery"),
                             (0, [["build", "--mode", "terminal-delivery"]]))
            self.assertEqual(run(linked, "--install", data.name),
                             (0, [["build"], ["verify"], ["tests"], ["install", "--install-to", str(data)]]))
            self.assertEqual(run(other, *selector), (0, [["build"], ["verify"], ["tests"]]))
