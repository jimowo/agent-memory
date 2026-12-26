"""Snapshot active requirements from installed package metadata (no imports)."""

import importlib.metadata as meta
import json
import sys
from pathlib import Path

from pip._vendor.packaging.requirements import Requirement
from pip._vendor.packaging.utils import canonicalize_name as norm


def snapshot(folder):
    packages = {}
    for d in meta.distributions(path=[str(folder)]):
        name = norm(d.name)
        if name == "memo-field":
            continue
        deps = set()
        for spec in d.requires or []:
            req = Requirement(spec)
            if req.marker is None or req.marker.evaluate({"extra": ""}):
                deps.add(norm(req.name))
        packages[name] = [d.version, sorted(deps)]
    return dict(sorted(packages.items()))


def closure(packages, root):
    todo = [root]
    result = {}
    while todo:
        name = todo.pop()
        if name not in result:
            result[name], deps = packages[name]
            todo.extend(deps)
    return sorted(f"{n}=={v}" for n, v in result.items())


if __name__ == "__main__":
    Path(".cache/rc023").mkdir(parents=True, exist_ok=True)
    for name, root in zip(
        ("base", "compare"), (sys.prefix, ".cache/compare"), strict=True
    ):
        p = snapshot(Path(root) / "Lib/site-packages")
        Path(f".cache/rc023/{name}.json").write_text(
            json.dumps(p, indent=2), encoding="utf8"
        )
        print(name, len(p))
        for n, (_, deps) in p.items():
            if deps:
                try:
                    print(n, len(closure(p, n)))
                except KeyError as e:
                    print(n, "missing", e)
