"""Recreate the historical relative paths without changing any frozen source bytes."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = HERE / "results"
# These are the exact pre-package files, already tracked by the v0.12 snapshot.
LEGACY_CORE = (
    "memo_field", "activation", "graph", "retrieval", "reader", "enrichment",
    "memo_siliconflow", "closerouter", "cached_sf", "bench_longmemeval",
)


def link_directory(source, target):
    if os.name == "nt":
        # A directory junction works without Windows developer mode.
        import _winapi
        _winapi.CreateJunction(str(source), str(target))
    else:
        target.symlink_to(source, target_is_directory=True)


@contextmanager
def workspace():
    with TemporaryDirectory(prefix=".replay-", dir=ROOT) as tmp:
        work = Path(tmp)
        snapshot = RESULTS / "v012/candidates/snapshot"
        sources = [snapshot / f"{name}.py" for name in LEGACY_CORE]
        sources.extend((HERE / "scripts").glob("v*/*.py"))
        sources.extend((HERE / "tests").glob("test_*.py"))
        for source in sources:
            target = work / source.name
            if target.exists():
                raise RuntimeError(f"Duplicate historical module: {source.name}")
            shutil.copyfile(source, target)
        links = []
        try:
            for source in [*RESULTS.glob("v0*"), RESULTS / "comparison", ROOT / ".cache"]:
                if source.is_dir():
                    link = work / source.name
                    link_directory(source, link)
                    links.append(link)
            yield work
        finally:
            for link in links:
                if os.name == "nt":
                    link.rmdir()
                else:
                    link.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("verify", "test", "replay"))
    command = parser.parse_args().command
    with workspace() as work:
        if command == "test":
            tests = sorted(p.stem for p in work.glob("test_*.py"))
            if not (work / ".cache/beam100.parquet").is_file():
                tests.remove("test_v015")
                print("Skipping test_v015: local BEAM parquet not installed", flush=True)
            args = ["-m", "unittest", "-q", *tests]
        elif command == "verify":
            args = ["freeze_v015.py", "--verify"]
        else:
            for name in ("beam100.parquet", "lme_s.json"):
                if not (work / ".cache" / name).is_file():
                    parser.error(f"Missing .cache/{name}. See benchmarks/README.md for replay requirements.")
            args = ["predict_v015.py"]
        return subprocess.call([sys.executable, "-X", "utf8", *args], cwd=work)


if __name__ == "__main__":
    raise SystemExit(main())
