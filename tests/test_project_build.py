import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools.project_build import ROOT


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

            # Historical arguments still select the integration worktree. CK preparation uses this checkout.
            linked = main / "local/phase53-worktree/install.cmd"
            linked.parent.mkdir(parents=True)
            for result in (0, 17):
                linked.write_text(
                    f'@echo off\nif "%~1"=="" exit /b {result}\n'
                    f'if "%~1"=="--install" if "%~2"=="staging Data" exit /b {result}\nexit /b 99\n')
                self.assertEqual(run(main), (0, preparation))
                self.assertEqual(run(main, "--install", data.name), (result, []))

            script = main / "rebuild-phase53.cmd"
            shutil.copyfile(ROOT / script.name, script)
            self.assertEqual(run(main), (0, [["build"], ["verify"]]))
            self.assertEqual(run(main, "verify", "--fail-verify"), (8, [["verify", "--fail-verify"]]))
            (linked.parent / script.name).write_text(
                '@echo off\nif "%~1"=="" exit /b 0\n'
                'if "%~1"=="build" if "%~2"=="--mode" if "%~3"=="terminal-delivery" exit /b 17\nexit /b 99\n')
            self.assertEqual(run(main), (0, []))
            self.assertEqual(run(main, "build", "--mode", "terminal-delivery"), (17, []))
