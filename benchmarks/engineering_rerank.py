"""Supplementary complete v0.20 reranking reference. Offline by default."""

import argparse
import json
from pathlib import Path

import numpy as np

from memo_field import Field
from memo_field.fusion import fuse
from memo_field.neural import top
from memo_field.qa import Models, live_post, rerank

from .engineering import corpus
from .representations import metrics, qwen, timed


def run(root, execute=False):
    docs, questions, gold = corpus()
    folder = root / "qwen"
    dense = np.vstack(
        [qwen(folder, docs[i : i + 64])[0] for i in range(0, len(docs), 64)]
    )
    hist = [{"text": s} for s in docs]
    f = Field(":memory:", "dev", "engineering")
    ids = {f.remember(body, key=str(i))["id"]: i for i, body in enumerate(docs)}
    models = Models(live_post, 40)
    ranks = []
    total = []
    rerank_ms = []
    cache = root / "rerank"
    cache.mkdir(exist_ok=True)
    import hashlib

    for query in questions:
        q, net = qwen(folder, [query])

        def pool(query=query, q=q):
            g = [ids[x["id"]] for x in f.recall(query, limit=50)["hits"]]
            return fuse(g, top(dense @ q[0]), 1, True)

        keys, ms = timed(pool)
        path = (
            cache / hashlib.sha256(json.dumps([query, docs, keys]).encode()).hexdigest()
        )
        if not path.exists():
            if not execute:
                raise ValueError("missing Qwen rerank cache")
            order, remote = timed(
                lambda query=query, keys=keys: rerank(models, query, hist, keys)
            )
            path.write_text(json.dumps([order, remote]), encoding="utf8")
        order, remote = json.loads(path.read_bytes())
        if sorted(order) != sorted(keys):
            raise ValueError("invalid cached rerank")
        ranks.append(order)
        total.append(ms + net + remote)
        rerank_ms.append(remote)
    f.db.close()
    return {
        **metrics(ranks, gold),
        "serial_p95_ms": round(float(np.percentile(total, 95)), 3),
        "rerank_p95_ms": round(float(np.percentile(rerank_ms, 95)), 3),
        "ranked": [r[:5] for r in ranks],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    print(json.dumps(run(args.root, args.execute), indent=2))
