"""Reindex raw SiliconFlow batch responses by text hash for offline inference."""

import os
import hashlib
import json
import sqlite3
from pathlib import Path

import numpy as np

from memo_field.cached_sf import Cached
from memo_field.memo_siliconflow import EMBED

ROOT = Path(os.getenv("MEMO_BENCH_ROOT", Path(__file__).resolve().parents[1])).resolve()
CACHE = ROOT / ".cache"
INDEX = CACHE / "lme-batches.sqlite"


def chunks(session):
    for turn in session:
        text = turn["role"] + ": " + turn["content"]
        for offset in range(0, len(text), 15000):
            yield text[offset : offset + 15000].strip()


def key(text, group):
    return bytes([group]) + hashlib.sha256(text.encode()).digest()


def build():
    # Grouping reconstructs original batch boundaries only. No labels enter the index.
    groups = [set(), set(), set()]
    for row in json.loads((CACHE / "lme_s.json").read_bytes()):
        group = (
            1
            if row["question_id"].endswith("_abs")
            else (
                0
                if row["question_type"]
                in {"multi-session", "knowledge-update", "temporal-reasoning"}
                else 2
            )
        )
        groups[group].add(row["question"])
        for session in row["haystack_sessions"]:
            groups[group].update(text[:384] for text in chunks(session))
    client = Cached(None, 0, CACHE / "v011")
    db = sqlite3.connect(INDEX)
    with db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS vectors(hash BLOB PRIMARY KEY, embedding BLOB NOT NULL) WITHOUT ROWID"
        )
        for group_id, group in enumerate(groups):
            texts = sorted(group)
            print(len(texts), "texts", flush=True)
            for i in range(0, len(texts), 64):
                batch = texts[i : i + 64]
                result = client.post(
                    "/v1/embeddings", dict(model=EMBED, input=batch, dimensions=512)
                )
                data = sorted(result["data"], key=lambda x: x["index"])
                if [x["index"] for x in data] != list(range(len(batch))):
                    raise ValueError("invalid indices")
                vectors = np.asarray([x["embedding"] for x in data], dtype="<f4")
                if vectors.shape != (len(batch), 512):
                    raise ValueError("invalid dimensions")
                db.executemany(
                    "INSERT OR REPLACE INTO vectors VALUES (?,?)",
                    [
                        (key(t, group_id), v.tobytes())
                        for t, v in zip(batch, vectors, strict=True)
                    ],
                )
    print(
        db.execute("SELECT count(*) FROM vectors").fetchone(),
        len(client.calls),
        "cached batches",
    )
    db.close()


if __name__ == "__main__":
    build()
