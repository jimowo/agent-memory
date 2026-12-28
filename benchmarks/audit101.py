"""Audit the published hashes and rescore exact lock order without executing patches."""

import hashlib
import json
import re
from pathlib import Path

from .experiment_store import digest, require

OUT = Path(__file__).parent / "results/v101"


def load(stem):
    return json.loads((OUT / (stem + ".json")).read_bytes())


def audit():
    runtimes = load("matrix")
    matrix = set()
    for r in runtimes:
        require(r["result"] == "pass" and r["unit"] == 159 and r["regression"] == 71)
        matrix.add(
            (r["runtime"].split("-")[0], re.search(r" 3\.(1[1-4])\.", r["runtime"])[1])
        )
    require(len(matrix) == len(runtimes) == 12)
    for name, h in load("validated").items():
        path = OUT / name if name == "deps.json" else OUT.parents[1] / name
        require(hashlib.sha256(path.read_bytes()).hexdigest() == h)
    extra = load("additional_lock")
    require(
        extra["packages"] == digest(load("extended"))
        and extra["parent"] == digest(load("validated"))
    )
    require(
        extra["code"]
        == digest((OUT.parents[1] / "extra101.py").read_text(encoding="utf8"))
    )
    submissions = load("submissions")
    for stage, source, n in (("results", "deps", 12), ("additional", "extended", 6)):
        rows = load(stage)
        packages = load(source)
        tasks = {r["task"] for r in rows}
        require(len(tasks) == n and len(rows) == 3 * n)
        for arm in ("none", "graph", "enhanced"):
            items = [r for r in rows if r["arm"] == arm]
            require(len(items) == n and {r["task"] for r in items} == tasks)
            corrected = 0
            for r in items:
                name = r["task"]
                answer = submissions[name + "-" + arm]
                require(digest(answer) == r["patch"] and 1 <= len(r["calls"]) <= 2)
                if name not in packages:
                    corrected += r["correct"]
                    continue
                todo = [name]
                pins = {}
                while todo:
                    pkg = todo.pop()
                    if pkg not in pins:
                        pins[pkg], deps = packages[pkg]
                        todo.extend(deps)
                lines = [p + "==" + pins[p] for p in sorted(pins)]
                require(r["correct"] == (sorted(lines) == answer.splitlines()))
                corrected += lines == answer.splitlines()
            print(
                stage,
                arm,
                sum(r["correct"] for r in items),
                corrected,
                sum(len(r["calls"]) for r in items),
                sum(c["tokens"] for r in items for c in r["calls"]),
            )


if __name__ == "__main__":
    audit()
