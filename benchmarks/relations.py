"""Synthetic typed paths and the unchanged v0.21 Chinese control."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from math import ceil
from memo_field import Field
from .engineering import corpus


def evaluate():
    with TemporaryDirectory() as d:
        path = Path(d) / "test.sqlite"
        f = Field(path, "dev", "prod")
        other = Field(path, "dev", "test")
        cases = []
        forbidden = set()
        for i in range(24):
            chain = [
                f"Cart{i} 依赖 Cache{i}",
                f"Cache{i} 部署在 Host{i}",
                f"Host{i} 由 Team{i} 负责",
                f"Team{i} 位于 City{i}",
            ]
            n = 2 + i % 3
            q = (
                f"Cart{i} "
                + [
                    "依赖的组件部署在哪",
                    "依赖组件所在主机由谁负责",
                    "依赖组件所在主机的负责人位于哪里",
                ][n - 2]
            )
            forbidden.add(other.remember(chain[0])["id"])
            key = f"route{i}"
            forbidden.add(f.remember(f"Cart{i} 依赖 Old{i}", key=key)["id"])
            ids = [f.remember(chain[0], key=key, replace=True)["id"]]
            ids.extend(f.remember(t)["id"] for t in chain[1:])
            f.remember(f"Cache{i} 使用 Shared")
            f.remember(f"Cart{i} 的监控由公共平台处理")
            cases.append((q, set(ids[:n])))
        for i in range(16):
            f.remember(f"Shared 依赖 Noise{i}")
        other.db.close()
        ctrl = Field(":memory:", "dev", "control")
        docs, queries, gold = corpus()
        mids = [ctrl.remember(t)["id"] for t in docs]
        output = {}
        for mode in ("graph", "typed", "ppr"):
            times = []
            scores = [0] * 3
            leak = 0
            for q, g in cases:
                start = perf_counter()
                hits = f.recall(q, mode=mode, limit=5)["hits"]
                times.append((perf_counter() - start) * 1000)
                ids = {row["id"] for row in hits}
                scores[len(g) - 2] += int(g <= ids)
                leak += len(ids & forbidden)
            control = [0, 0]
            for q, gs in zip(queries, gold, strict=True):
                got = {r["id"] for r in ctrl.recall(q, mode=mode, limit=5)["hits"]}
                control[len(gs) - 1] += int({mids[i] for i in gs} <= got)
            output[mode] = {
                "complete": scores,
                "forbidden": leak,
                "control": control,
                "p95_ms": round(sorted(times)[ceil(0.95 * len(times)) - 1], 3),
            }
        ctrl.db.close()
        f.db.close()
        return output


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
