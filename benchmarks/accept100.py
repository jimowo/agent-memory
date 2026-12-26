"""Offline coding-agent tool acceptance on isolated SQLite fixtures."""

import json
import re
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from memo_field import Field, invoke

from .experiment_store import require


def pin_file(field, root, mode, query):
    if mode == "enhanced":
        try:
            lock = invoke(field, "render_lock", {"root": root})
        except ValueError as e:
            if "unresolved dependencies" not in str(e):
                raise
            return None, []
        return "\n".join(lock["pins"]), lock["evidence"]
    hits = (
        invoke(field, "recall", {"query": query, "limit": 5})["hits"]
        if mode == "graph"
        else []
    )
    todo = [root]
    pins = {}
    ids = []
    while todo:
        package = todo.pop()
        if package in pins:
            continue
        for hit in hits:
            if hit["body"].startswith(package + " version is "):
                pins[package] = hit["body"].split()[-1]
                ids.append(hit["id"])
            if hit["body"].startswith(package + " depends on "):
                todo.append(hit["body"].split()[-1])
                ids.append(hit["id"])
        if package not in pins:
            return None, []
    return "\n".join(f"{name}=={pins[name]}" for name in sorted(pins)), ids


def task(folder, language, kind, index):
    path = folder / "agent.sqlite"
    other = Field(path, "agent", "unrelated", offline=True)
    field = Field(path, "agent", "release", offline=True)
    root = f"engine{index}"
    chinese = language == "zh"
    try:
        other.remember(f"{root} version is 99")
        if kind in ("current", "history"):
            label = "构建缓存路径" if chinese else "build cache path"
            key = f"{root} {label}"
            other.remember(f"{key} = /wrong")
            old = field.remember(f"{key} = /archive/{index}", key=key, source="old")
            current = field.remember(
                f"{key} = /build/{index}", key=key, source="current", replace=True
            )
            when = old["start"] if kind == "history" else ""
            expected = f"CACHE=/{'archive' if when else 'build'}/{index}"
            evidence = {(old if when else current)["id"]}
            query = (
                f"查询 {root} 的{label}" if chinese else f"Find the {label} for {root}"
            )
        else:
            packages = [root, "adapter", "codec", "parser"]
            pins = {}
            evidence = set()
            for i, package in enumerate(packages):
                if i + 1 < len(packages):
                    evidence.add(
                        field.remember(f"{package} depends on {packages[i + 1]}")["id"]
                    )
                if kind == "missing" and i == len(packages) - 1:
                    continue
                version = f"{i + 1}.{index}"
                field.remember(f"{package} version is 0", key=package)
                evidence.add(
                    field.remember(
                        f"{package} version is {version}", key=package, replace=True
                    )["id"]
                )
                pins[package] = version
            expected = (
                None
                if kind == "missing"
                else "\n".join(f"{p}=={pins[p]}" for p in sorted(pins))
            )
            query = (
                f"生成 {root} 依赖版本锁定文件"
                if chinese
                else f"Generate dependency version lock for {root}"
            )
        results = []
        for mode in ("none", "graph", "enhanced"):
            start = time.perf_counter()
            if kind in ("current", "history"):
                hits = (
                    []
                    if mode == "none"
                    else invoke(
                        field, "recall", {"query": query, "as_of": when, "limit": 5}
                    )["hits"]
                )
                body = None
                ids = []
                for hit in hits:
                    match = re.fullmatch(re.escape(key) + r" = (/\S+)", hit["body"])
                    if match:
                        body = "CACHE=" + match[1]
                        ids = [hit["id"]]
                        break
            else:
                body, ids = pin_file(field, root, mode, query)
            output = folder / (
                mode + (".env" if kind in ("current", "history") else ".lock")
            )
            if body is not None:
                output.write_text(body, encoding="utf8")
            elapsed = 1000 * (time.perf_counter() - start)
            actual = output.read_text(encoding="utf8") if output.exists() else None
            wrong = bool(set(ids) - evidence)
            ok = actual == expected and (
                not ids if expected is None else set(ids) == evidence
            )
            results.append(
                {
                    "case": f"{language}-{kind}-{index}",
                    "arm": mode,
                    "correct": ok,
                    "misquote": wrong,
                    "ms": round(elapsed, 3),
                }
            )
        return results
    finally:
        other.db.close()
        field.db.close()


def run():
    rows = []
    with patch(
        "socket.socket.connect", side_effect=AssertionError("unexpected network")
    ) as network:
        for language in ("zh", "en"):
            for kind in ("current", "history", "lock", "missing"):
                for index in range(3):
                    with tempfile.TemporaryDirectory() as folder:
                        rows.extend(task(Path(folder), language, kind, index))
        network.assert_not_called()
    metrics = {}
    for mode in ("none", "graph", "enhanced"):
        items = [x for x in rows if x["arm"] == mode]
        metrics[mode] = {
            lang: sum(x["correct"] for x in items if x["case"].startswith(lang))
            for lang in ("zh", "en")
        }
        metrics[mode]["misquote"] = sum(x["misquote"] for x in items)
        metrics[mode]["p95_ms"] = sorted(x["ms"] for x in items)[22]
    print(metrics)
    require(
        all(
            metrics["enhanced"][k] >= metrics["graph"][k]
            and metrics["enhanced"][k] > metrics["none"][k]
            for k in ("zh", "en")
        )
    )
    require(
        metrics["enhanced"]["zh"] + metrics["enhanced"]["en"] >= 22
        and metrics["enhanced"]["misquote"] == 0
    )
    return {"metrics": metrics, "network": 0, "rows": rows}


if __name__ == "__main__":
    data = run()
    dest = Path(".cache/accept100.json")
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n")
