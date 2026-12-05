"""Install the verified Phase 1.2 ESP into the PC game's Data folder for Creation Kit."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile

PLUGIN = "F4UAExtended.esp"
SOURCE = Path(__file__).resolve().parents[1] / "build" / PLUGIN
SHA256 = "f69047bd9a1ddefa9bf78dc88e92df7eca968a68177c4266e7453536be234b2e"
DEFAULT_DATA = Path(r"D:\Games\Steam\steamapps\common\Fallout 4\Data")


def install(source, data):
    if not (data / "Fallout4.esm").is_file():
        raise ValueError("Set --data to the game's Data directory containing Fallout4.esm.")
    if not source.is_file():
        raise ValueError(f"Build Phase 1.2 first (see docs/phase12.md). Missing {source}")
    plugin = source.read_bytes()
    if hashlib.sha256(plugin).hexdigest() != SHA256:
        raise ValueError(f"The build does not match the verified Phase 1.2 SHA-256: {source}")

    destination = data / PLUGIN
    if not destination.exists():
        # Expose the complete ESP to CK in one step, even if two installs run together.
        out = tempfile.NamedTemporaryFile(dir=data, suffix=".tmp", delete=False)
        temporary = Path(out.name)
        try:
            with out:
                out.write(plugin)
            try:
                if os.name == "nt":
                    temporary.rename(destination)  # Windows refuses to replace an existing file.
                else:
                    os.link(temporary, destination)
            except FileExistsError:
                pass  # Check the winning copy below.
        finally:
            temporary.unlink(missing_ok=True)
    if destination.read_bytes() != plugin:
        raise ValueError(f"A different file already exists at {destination}. Review that copy before installing.")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=os.environ.get("F4UA_DATA") or DEFAULT_DATA,
                        help="installed Fallout 4 Data folder (defaults to F4UA_DATA or this PC's Steam install)")
    args = parser.parse_args()
    try:
        installed = install(SOURCE, args.data)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Verified {installed}\nReopen the Creation Kit plug-in list and select {PLUGIN}.")
