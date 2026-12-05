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
            parent = Path(temp)
            main = parent / "main checkout"
            other = parent / "other checkout"
            for checkout in (main, other):
                (checkout / "tools").mkdir(parents=True)
                (checkout / "tools/__init__.py").touch()
                (checkout / "tests").mkdir()
                fixture = ("import json, sys\n"
                           "with open('calls', 'a') as f: print(json.dumps(sys.argv[1:]), file=f)\n"
                           "sys.exit(9 if '--fail-build' in sys.argv else 0)\n")
                (checkout / "tools/base_port.py").write_text(fixture)
                (checkout / "tools/alternate.py").write_text(fixture)
                (checkout / "tests/test_gate.py").write_text(
                    "import os, unittest\nclass Gate(unittest.TestCase):\n"
                    "    def test_gate(self):\n"
                    "        with open('calls', 'a') as f: print('[\"tests\"]', file=f)\n"
                    "        self.assertFalse(os.getenv('FAIL_TEST_GATE'))\n")
            command = [sys.executable, str(main / "tools/project_build.py")]
            shutil.copyfile(ROOT / "tools/project_build.py", main / "tools/project_build.py")
            data = parent / "staging Data"
            data.mkdir()
            archive = parent / "F4UA.7z"
            archive.touch()
            env = {**os.environ, "F4UA_PYTHON": sys.executable, "F4UA_ARCHIVE": str(archive)}

            def run(checkout, *args, fail_tests=False):
                calls = checkout / "calls"
                calls.write_text("")
                result = subprocess.run([*command, *args], cwd=parent, capture_output=True,
                                        env={**env, "FAIL_TEST_GATE": "1" if fail_tests else ""})
                return result.returncode, [json.loads(line) for line in calls.read_text().splitlines()]

            code, steps = run(main)
            self.assertEqual((code, [s[0] for s in steps]), (0, ["build", "verify", "tests"]))
            self.assertEqual(steps[0][1:], ["--archive", str(archive)])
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

            # The main checkout must follow edits in the integration worktree.
            shutil.copyfile(ROOT / "install.cmd", main / "install.cmd")
            command = [str(main / "install.cmd")]
            self.assertEqual(run(main), (1, []))
            linked = main / "local/phase53-worktree/install.cmd"
            linked.parent.mkdir(parents=True)
            for result in (0, 17):
                linked.write_text(
                    f'@echo off\nif "%~1"=="" exit /b {result}\n'
                    f'if "%~1"=="--install" if "%~2"=="staging Data" exit /b {result}\nexit /b 99\n')
                self.assertEqual(run(main), (result, []))
                self.assertEqual(run(main, "--install", data.name), (result, []))
            script = main / "rebuild-phase53.cmd"
            command = [str(script)]
            shutil.copyfile(ROOT / script.name, script)
            self.assertEqual(run(main)[0], 1)
            (linked.parent / script.name).write_text(
                '@echo off\nif "%~1"=="" exit /b 0\n'
                'if "%~2"=="terminal-delivery" exit /b 17\nexit /b 99\n')
            self.assertEqual(run(main), (0, []))
            self.assertEqual(run(main, "--mode", "terminal-delivery"), (17, []))
