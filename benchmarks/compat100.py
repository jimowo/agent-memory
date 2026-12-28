"""Run from a full tagged checkout with pip, setuptools, wheel and numpy."""

import platform
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    print(platform.platform(), sys.version, sqlite3.sqlite_version, flush=True)

    def run(*args):
        subprocess.run([sys.executable, "-m", *args], check=True, timeout=480)

    run("unittest", "-q")
    run("benchmarks", "test")
    run("benchmarks", "verify")
    run("benchmarks.accept100")
    with tempfile.TemporaryDirectory() as tmp:
        run("pip", "wheel", "--no-build-isolation", "--no-deps", "-w", tmp, ".")
        target = Path(tmp) / "installed"
        run(
            "pip",
            "install",
            "--no-index",
            "--no-deps",
            "--target",
            str(target),
            str(Path(tmp) / "memo_field-1.0.0-py3-none-any.whl"),
        )
        run("benchmarks.upgrade100", str(target))
    print("MATRIX PASS", flush=True)


if __name__ == "__main__":
    main()
