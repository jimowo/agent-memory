"""Explicitly fetch v0.20 Qwen baseline vectors for the synthetic fixtures."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from memo_field.qa import EMBED, EMBED_PATH, live_post

from .engineering import corpus


def fetch(folder):
    docs, questions, _ = corpus()
    folder.mkdir(exist_ok=True, parents=True)
    batches = [docs[i : i + 64] for i in range(0, len(docs), 64)] + [
        [q] for q in questions
    ]
    for batch in batches:
        path = folder / hashlib.sha256(json.dumps(batch).encode()).hexdigest()
        if path.exists():
            continue
        t = time.perf_counter()
        response = live_post(
            EMBED_PATH, {"model": EMBED, "input": batch, "dimensions": 512}
        )
        ms = (time.perf_counter() - t) * 1000
        rows = sorted(response["data"], key=lambda r: r["index"])
        if [r["index"] for r in rows] != list(range(len(batch))):
            raise ValueError("missing vectors")
        path.write_text(
            json.dumps([ms, [r["embedding"] for r in rows]]), encoding="utf8"
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--execute", action="store_true", required=True)
    p.add_argument("folder", type=Path)
    fetch(p.parse_args().folder)
