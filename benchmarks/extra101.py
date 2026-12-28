"""Supplemental held-out lock generation, reported separately from the primary trial."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import agent101 as agent
from .run032 import store

ROOTS = ("sphinx", "jsonschema", "jupyter-client", "black", "fastapi", "pytest-cov")


def run(live):
    agent.PACKAGES = json.loads((agent.OUT / "extended.json").read_bytes())
    agent.LOCKS = ROOTS
    agent.WORK = agent.ROOT / ".cache/agent101extra"
    agent.WORK.mkdir(exist_ok=True, parents=True)
    jobs = sorted([(n, a) for n in ROOTS for a in agent.ARMS], key=agent.digest)
    store(
        agent.OUT / "additional_lock.json",
        {
            "roots": list(ROOTS),
            "packages": agent.digest(agent.PACKAGES),
            "code": agent.digest(Path(__file__).read_text(encoding="utf8")),
            "parent": agent.digest(
                json.loads((agent.OUT / "validated.json").read_bytes())
            ),
        },
    )
    if live:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(agent.submit, jobs))
    rows = [agent.score(j) for j in jobs]
    store(agent.OUT / "additional.json", rows)
    for a in agent.ARMS:
        sub = [r for r in rows if r["arm"] == a]
        print(
            a,
            sum(r["correct"] for r in sub),
            [r["task"] for r in sub if not r["correct"]],
            sum(len(r["calls"]) for r in sub),
            sum(c["tokens"] for r in sub for c in r["calls"]),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    run(parser.parse_args().live)
