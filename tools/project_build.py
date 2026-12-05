"""Build and test a checkout, optionally staging the verified files in a Data directory."""
import argparse
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = Path(r"D:\Games\Steam\steamapps\common\Fallout 4\Data")


def main(argv):
    boundary = argv.index("--") if "--" in argv else len(argv)
    parser = argparse.ArgumentParser(prog="install.cmd", description=__doc__,
                                     epilog="Pass builder options after --.")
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
        font = checkout / "local/phase52"
        if checkout.parent.name == "local" and not (font / "OFL.txt").exists():
            font = checkout.parent / "phase52"
        env.setdefault("F4UA_FONT_DIR", str(font))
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
    sys.exit(main(sys.argv[1:]))
