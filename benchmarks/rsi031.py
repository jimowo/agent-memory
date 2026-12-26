"""Idempotent entry point for the registered v0.31 trial."""

import argparse

from . import memory030
from .audit031 import OUT, record
from .experiment_store import journal, require


def dispatch(live=False, pilot=False):
    memory030.archive()
    plan = memory030.plan()
    ids = {p["id"] for p in plan["next"]}
    if (OUT / "summary.json").exists():
        # A published run is only verified and indexed. Never bill it again.
        record()
        return 0
    with journal() as store:
        history = store.history()
    require(len(ids) == 2 and all(p["decision"] == "proposed" for p in plan["next"]))
    if any(
        r["parent"] in ids and r["decision"] in ("reject", "hold", "validate")
        for r in history
    ):
        print("prior decision exists; base retained")
        return 1
    from .run031 import run

    status = run(live, pilot)
    if not status and not pilot:
        record()
    return status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    raise SystemExit(dispatch(args.live, args.pilot))
