"""Optional local ONNX retrieval over an immutable, caller-scoped snapshot."""

import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np


def normalize(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def head(path, width):
    # Read only the raw half-precision tensors of the published BGE-M3 heads.
    # Never unpickle a model supplied by a caller.
    with zipfile.ZipFile(path) as archive:

        def tensor(n):
            return np.frombuffer(
                archive.read(f"{path.stem}/data/{n}"), dtype="<f2"
            ).astype("f")

        return tensor(0).reshape(width, 1024).T, tensor(1).reshape(width)


class Encoder:
    def __init__(self, path, model, threads=4):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        if model not in ("splade", "bge"):
            raise ValueError("unknown encoder")
        path = Path(path)
        self.model = model
        tok = Tokenizer.from_file(str(path / "tokenizer.json"))
        self.tokenizer = tok.compile() if hasattr(tok, "compile") else tok
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.session = ort.InferenceSession(
            str(path / "model.onnx"), opts, providers=["CPUExecutionProvider"]
        )
        if model == "bge":
            self.lex = head(path / "sparse_linear.pt", 1)
            self.col = head(path / "colbert_linear.pt", 1024)

    def encode(self, text):
        ids = list(self.tokenizer.encode(text).ids)
        if len(ids) > 128:
            ids = ids[:127] + ids[-1:]
        batch = np.array([ids], dtype=np.int64)
        mask = np.ones_like(batch)
        if self.model == "splade":
            logits = self.session.run(
                None,
                {
                    "input_ids": batch,
                    "input_mask": mask,
                    "segment_ids": np.zeros_like(batch),
                },
            )[0][0]
            weights = np.log1p(np.maximum(logits.max(axis=0), 0))
            return {
                "sparse": {int(i): float(weights[i]) for i in np.flatnonzero(weights)}
            }
        hidden = self.session.run(
            ["token_embeddings"], {"input_ids": batch, "attention_mask": mask}
        )[0][0]
        weights = np.maximum(hidden @ self.lex[0] + self.lex[1], 0).ravel()
        sparse = {}
        for i, v in zip(ids, weights, strict=True):
            if i not in (0, 1, 2, 3) and v > 0:
                sparse[i] = max(sparse.get(i, 0), float(v))
        multi = normalize(hidden[1:] @ self.col[0] + self.col[1])
        return {"dense": normalize(hidden[0]), "sparse": sparse, "multi": multi}


def top(scores, k=50):
    return np.argsort(-np.asarray(scores), kind="stable")[:k].tolist()


def rrf(*lanes, k=50):
    scores = defaultdict(float)
    for lane in lanes:
        for pos, key in enumerate(lane[:k], 1):
            scores[key] += 1 / (60 + pos)
    return sorted(scores, key=scores.get, reverse=True)[:k]


class SparseIndex:
    def __init__(self, rows):
        self.n = len(rows)
        posts = defaultdict(list)
        for i, row in enumerate(rows):
            for term, value in row.items():
                if value > 0:
                    posts[term].append((i, value))
        self.postings = {
            term: (
                np.array([i for i, v in p], dtype="<i4"),
                np.array([v for i, v in p], dtype="<f4"),
            )
            for term, p in posts.items()
        }

    def search(self, query, k=50):
        scores = np.zeros(self.n, dtype="f")
        for term, value in query.items():
            if term in self.postings:
                idx, weights = self.postings[term]
                scores[idx] += weights * value
        return [i for i in top(scores, k) if scores[i] > 0]

    def arrays(self):
        terms = np.asarray(list(self.postings), dtype="<i4")
        offsets = np.cumsum(
            [0] + [len(v[0]) for v in self.postings.values()], dtype="<i4"
        )
        return [terms, offsets] + [x for pair in self.postings.values() for x in pair]


def maxsim(query, docs, candidates):
    if not candidates:
        return []
    scores = [(query @ docs[i].T).max(axis=1).mean() for i in candidates]
    return [candidates[i] for i in top(scores, len(candidates))]


class NeuralIndex:
    """Search snapshot row positions. Rebuild after scope or visibility changes."""

    def __init__(self, encoder, texts):
        self.encoder = encoder
        rows = [encoder.encode(t) for t in texts]
        if not rows:
            raise ValueError("empty snapshot")
        self.sparse = SparseIndex([r["sparse"] for r in rows])
        if encoder.model == "bge":
            self.dense = np.stack([r["dense"] for r in rows])
            self.multi = [r["multi"] for r in rows]

    def rank(self, q, mode):
        if mode == "sparse":
            return self.sparse.search(q["sparse"])
        if self.encoder.model != "bge" or mode not in ("dense", "hybrid", "multi"):
            raise ValueError("unsupported mode")
        lane = top(self.dense @ q["dense"])
        if mode == "dense":
            return lane
        pool = rrf(lane, self.sparse.search(q["sparse"]))
        return maxsim(q["multi"], self.multi, pool) if mode == "multi" else pool

    def search(self, text, mode="sparse"):
        return self.rank(self.encoder.encode(text), mode)


class FieldIndex:
    """Read-only local index tied to a single Field, kind and optional as-of date."""

    def __init__(self, field, encoder, *, kind="", as_of=""):
        from .field import timestamp

        self._field = field
        self._at = timestamp(as_of) if as_of else None
        self._kind = kind
        self._scope = field.scope
        rows = self._visible()
        self._ids = [r["id"] for r in rows]
        self._index = NeuralIndex(encoder, [r["body"] for r in rows]) if rows else None
        self._check()

    def _visible(self):
        from .field import timestamp
        from .qa import visible

        if self._field.scope != self._scope:
            raise ValueError("field scope changed")
        return visible(self._field, self._at or timestamp(), self._kind)

    def _check(self):
        rows = self._visible()
        if [r["id"] for r in rows] != self._ids:
            raise ValueError("visible memories changed, rebuild the index")
        return rows

    def search(self, query, *, mode="sparse", limit=5):
        if type(limit) is not int or not 1 <= limit <= 50 or not query.strip():
            raise ValueError("require a query and limit 1-50")
        self._check()
        if self._index is None:
            return []
        indices = self._index.search(query, mode)
        rows = self._check()
        return [rows[i] for i in indices[:limit]]
