"""CPU retrieval ablation. All inputs must be local. No API calls."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from memo_field import Field
from memo_field.fusion import fuse
from memo_field.neural import Encoder, NeuralIndex, normalize, rrf, top

from .engineering import corpus


def timed(fn):
    start = perf_counter_ns()
    result = fn()
    return result, (perf_counter_ns() - start) / 1e6


def qwen(folder, batch):
    key = hashlib.sha256(json.dumps(batch).encode()).hexdigest()
    ms, rows = json.loads((folder / key).read_bytes())
    return normalize(np.array(rows, dtype="f")), ms


def metrics(ranks, gold):
    if len(ranks) != len(gold):
        raise ValueError("wrong question count")
    hits = pairs = recall = 0
    for rank, g in zip(ranks, gold, strict=True):
        if len(rank) > 50 or len(rank) != len(set(rank)):
            raise ValueError("bad ranking")
        ok = g.issubset(rank[:5])
        hits += int(len(g) == 1 and ok)
        pairs += int(len(g) == 2 and ok)
        recall += len(g.intersection(rank[:50]))
    return {"single_at_5": hits, "pair_complete_at_5": pairs, "recalled_at_50": recall}


def measure(root, repeats):
    docs, queries, gold = corpus()
    f = Field(":memory:", "dev", "engineering")
    ids = {f.remember(body, key=str(i))["id"]: i for i, body in enumerate(docs)}
    f.db.execute("VACUUM")

    def footprint(graph):
        import sqlite3

        snapshot = sqlite3.connect(":memory:")
        try:
            f.db.backup(snapshot)
            before = len(snapshot.serialize())
            snapshot.execute("DROP TABLE idx")
            if graph:
                snapshot.executescript(
                    "DROP TABLE stems; DROP TABLE links; DROP TABLE events;"
                )
            snapshot.execute("VACUUM")
            return before - len(snapshot.serialize())
        finally:
            snapshot.close()

    graph_size = footprint(True)
    dense = np.vstack(
        [qwen(root / "qwen", docs[i : i + 64])[0] for i in range(0, len(docs), 64)]
    )
    qvec = [qwen(root / "qwen", [q]) for q in queries]
    indexes = {}
    build = {}
    for name in ("splade", "bge"):
        enc = Encoder(root / name, name)
        indexes[name], build[name] = timed(lambda enc=enc: NeuralIndex(enc, docs))
    spl, bge = indexes["splade"], indexes["bge"]

    def sparse_bytes(index):
        return sum(a.nbytes for a in index.sparse.arrays())

    s = sparse_bytes(spl)
    d = dense.nbytes
    bd = bge.dense.nbytes
    bs = sparse_bytes(bge)
    multi = sum(x.nbytes for x in bge.multi) + 4 * (len(docs) + 1)
    sizes = {
        "bm25": footprint(False),
        "graph": graph_size,
        "qwen": d,
        "v020": graph_size + d,
        "splade": s,
        "graph_splade": graph_size + s,
        "splade_qwen": s + d,
        "three": graph_size + s + d,
        "bge_dense": bd,
        "bge_sparse": bs,
        "bge_hybrid": bd + bs,
        "bge_multi": bd + bs + multi,
    }
    order = defaultdict(list)
    scoring = defaultdict(list)
    total = defaultdict(list)
    enc_ms = defaultdict(list)

    def run_query(rep, i, query):
        query_vec, net = qvec[i]
        query_vec = query_vec[0]
        sq, st = timed(lambda: spl.encoder.encode(query))
        bq, bt = timed(lambda: bge.encoder.encode(query))
        if rep >= 0:
            for m, ms in [("splade", st), ("bge", bt), ("qwen", net)]:
                enc_ms[m].append(ms)

        def sql(mode):
            return [ids[x["id"]] for x in f.recall(query, limit=50, mode=mode)["hits"]]

        results = {}

        def record(name, fn, enc=0, parts=()):
            rank, ms = timed(fn)
            ms += sum(results[k][1] for k in parts)
            results[name] = (rank, ms)
            if rep == 0:
                order[name].append(rank)
            if rep >= 0:
                if rank != order[name][i]:
                    raise ValueError("unstable ranks")
                scoring[name].append(ms)
                total[name].append(ms + enc)
            return rank

        record("bm25", lambda: sql("classic"))
        g = record("graph", lambda: sql("graph"))
        q = record("qwen", lambda: top(dense @ query_vec), net)
        z = record("splade", lambda: spl.rank(sq, "sparse"), st)
        record("v020", lambda: fuse(g, q, 1, True), net, ("graph", "qwen"))
        record("graph_splade", lambda: rrf(g, z), st, ("graph", "splade"))
        record("splade_qwen", lambda: rrf(z, q), st + net, ("splade", "qwen"))
        record("three", lambda: rrf(g, q, z), st + net, ("graph", "qwen", "splade"))
        for mode in ("dense", "sparse", "hybrid", "multi"):
            record("bge_" + mode, lambda mode=mode: bge.rank(bq, mode), bt)

    for rep in range(-1, repeats):
        for i, query in enumerate(queries if rep >= 0 else queries[:2]):
            run_query(rep, i, query)
    f.db.close()

    def p95(samples):
        return round(float(np.percentile(samples, 95)), 3)

    def unknown(model):
        tok = indexes[model].encoder.tokenizer
        ids = [i for t in docs + queries for i in list(tok.encode(t).ids)[1:-1]]
        return [ids.count(100 if model == "splade" else 3), len(ids)]

    return {
        "n": len(docs),
        "queries": len(queries),
        "repeats": repeats,
        "build_ms": build,
        "unknown": {m: unknown(m) for m in indexes},
        "encode_p95_ms": {k: p95(v) for k, v in enc_ms.items()},
        "results": {
            k: dict(
                **metrics(v, gold),
                bytes=sizes[k],
                score_p95_ms=p95(scoring[k]),
                serial_p95_ms=p95(total[k]),
            )
            for k, v in order.items()
        },
        "ranked": {k: [row[:5] for row in v] for k, v in order.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    print(json.dumps(measure(args.root, args.repeats), indent=2))
