"""Run the bundled or host-selected Starry Forge executable."""

import os
import subprocess
import sys
from pathlib import Path


def main():
    configured = os.environ.get("STARRY_FORGE_BIN")
    executable = Path(configured) if configured else (
        Path(__file__).resolve().parent.parent / "bin" /
        ("starry-forge.exe" if os.name == "nt" else "starry-forge")
    )
    if not executable.is_absolute() or not executable.is_file():
        sys.exit("Set STARRY_FORGE_BIN to an absolute path to Starry Forge.")
    try:
        return subprocess.run([str(executable), *sys.argv[1:]], check=False).returncode
    except OSError as error:
        sys.exit(f"Could not start Starry Forge: {error}")


if __name__ == "__main__":
    sys.exit(main())
