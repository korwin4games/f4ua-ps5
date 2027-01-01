"""Build and test a checkout, optionally staging the verified files in a Data directory."""
import argparse
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = Path(r"D:\Games\Steam\steamapps\common\Fallout 4\Data")


def default_font_dir(checkout):
    local = checkout / "local/phase52"
    cached = checkout / "build/artifacts/inputs/fonts"
    if not (cached / "OFL.txt").is_file():
        cached = checkout / "build/phase52-fonts"
    if (local / "OFL.txt").is_file():
        return local
    if (cached / "OFL.txt").is_file():
        return cached
    return checkout.parent / "phase52" if checkout.parent.name == "local" else local


def launch(argv):
    if not argv:
        return subprocess.run([sys.executable, "-B", "-m", "tools.current_package"], cwd=ROOT).returncode
    first = argv[0]
    if first == "ps4test":
        return subprocess.run([sys.executable, "-B", "-m", "tools.ps4_diagnostics", *argv[1:]], cwd=ROOT).returncode
    if first == "qa":
        return subprocess.run([sys.executable, "-B", "-m", "tools.verification", *argv[1:]], cwd=ROOT).returncode
    if first == "perks070":
        return subprocess.run([sys.executable, "-B", "-m", "tools.phase4326", "--perks", *argv[1:]], cwd=ROOT).returncode
    if first == "candidate070":
        return subprocess.run([sys.executable, "-B", "-m", "tools.phase4326", "--integrated", *argv[1:]], cwd=ROOT).returncode
    if first == "unified070":
        return subprocess.run([sys.executable, "-m", "tools.phase4326", "--unified", *argv[1:]], cwd=ROOT).returncode
    if first == "package070":
        return subprocess.run([sys.executable, "-m", "tools.phase4326", *argv[1:]], cwd=ROOT).returncode
    if first == "workshop":
        return subprocess.run([sys.executable, "-m", "tools.phase4321", *argv[1:], "--candidate"],
                              cwd=ROOT).returncode
    if first in ("build", "verify", "install", "--platform") or first.startswith("--platform="):
        args = ["install", *argv] if first.startswith("--platform") else list(argv)
        if not any(arg == "--platform" or arg.startswith("--platform=") for arg in args):
            args.extend(["--platform", "all"])
        return subprocess.run([sys.executable, "-m", "tools.phase54", *args], cwd=ROOT).returncode

    historical = ROOT / "local/phase53-worktree"
    checkout = historical if (historical / "tools/phase53.py").is_file() else ROOT
    if first == "phase53":
        steps = [argv[1:]] if argv[1:] else [["build"], ["verify"]]
        for step in steps:
            code = subprocess.run([sys.executable, "-m", "tools.phase53", *step], cwd=checkout).returncode
            if code:
                return code
        return 0
    return main(["--unified", "--checkout", str(checkout), *argv])


def main(argv):
    boundary = argv.index("--") if "--" in argv else len(argv)
    parser = argparse.ArgumentParser(prog="install.cmd", description=__doc__,
                                     epilog="With no arguments, install the verified build/current package. "
                                            "Use build, verify or install [--platform pc|ps5|xbox|all] for a single "
                                            "operation, or phase53 [action] for the historical package. "
                                            "Pass custom builder options after --.")
    parser.add_argument("--checkout", type=Path, default=ROOT, help="checkout to build (default: launcher checkout)")
    parser.add_argument("--unified", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--builder", help="override the launcher's default builder module")
    configured_data = Path(os.environ.get("F4UA_DATA", DEFAULT_DATA))
    parser.add_argument("--install", type=Path, nargs="?", const=configured_data, metavar="DATA",
                        help="stage after successful tests (default destination: %(const)s)")
    args = parser.parse_args(argv[:boundary])
    if args.unified and args.builder is None:
        args.builder = "tools.phase53"
        if args.install is None:
            args.install = configured_data
    args.builder = args.builder or "tools.base_port"
    builder_args = argv[boundary + 1:]
    checkout = args.checkout.resolve()
    if not (checkout / "tools").is_dir() or not (checkout / "tests").is_dir():
        parser.error(f"missing tools or tests in {checkout}")
    if args.install is not None and not args.install.is_dir():
        parser.error(f"installation directory does not exist: {args.install}")

    env = os.environ.copy()
    data = Path(env.setdefault("F4UA_DATA", str(DEFAULT_DATA))).resolve()
    env["F4UA_DATA"] = str(data)
    env.setdefault("F4UA_MASTER", str(data / "Fallout4.esm"))
    env.setdefault("F4UA_TEMPLATE", str(data / "F4UAProbeTemplate.esp"))
    archive = checkout.parent / "F4UA.7z"
    if not archive.is_file():
        archive = ROOT.parent / "F4UA.7z"
    if not archive.is_file() and checkout.parent.name == "local":
        archive = checkout.parents[2] / "F4UA.7z"
    archive = Path(env.get("F4UA_ARCHIVE", archive)).resolve()
    env["F4UA_ARCHIVE"] = str(archive)
    if args.builder == "tools.base_port":
        builder_args = ["--archive", str(archive), *builder_args]
    if args.builder in ("tools.phase53", "tools.phase54"):
        env.setdefault("F4UA_FONT_DIR", str(default_font_dir(checkout)))
    builder = [sys.executable, "-m", args.builder]
    steps = [[*builder, "build", *builder_args]]
    if args.install is None or args.builder in ("tools.phase53", "tools.phase54"):
        steps.append([*builder, "verify", *builder_args])
    steps.append([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"])
    if args.install is not None:
        steps.append([*builder, "install", *builder_args, "--install-to", str(args.install.resolve())])
        print(f"Install destination: {args.install.resolve()}", flush=True)
    for step in steps:
        print(f"[{checkout}] {subprocess.list2cmdline(step)}", flush=True)
        result = subprocess.run(step, cwd=checkout, env=env)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    sys.exit(launch(argv[1:]) if argv[:1] == ["--launcher"] else main(argv))
