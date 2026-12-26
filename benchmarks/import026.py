"""Import local Scrapling text exports. No downloads or model calls."""

import json
import sys
from pathlib import Path

from .blind026 import OUT, WORK, digest, load


def prepare(text, offset):
    # Repair only the three unescaped title strings in the frozen text exports.
    text = text.replace("\n", " ")
    for title in ('"Q" Is for Quarry', '"J" Is for Judgment', 'Timothy "Yogi" Watts'):
        text = text.replace(title, title.replace('"', '\\"'))
    rows = json.loads(text)["rows"]
    if [r["row_idx"] for r in rows] != list(range(offset, offset + 100)) or any(
        r["truncated_cells"] for r in rows
    ):
        raise ValueError("unexpected indices or truncated cells")
    return "".join(
        json.dumps(r["row"], ensure_ascii=False, separators=(",", ":")) + "\n"
        for r in rows
    ).encode()


if __name__ == "__main__":
    root = Path(sys.argv[1])
    WORK.mkdir(exist_ok=True, parents=True)
    for i, expected in enumerate(load(OUT / "freeze.json")["blocks"], 1):
        data = prepare((root / f"{100 * i}.txt").read_text(encoding="utf8"), 100 * i)
        if digest(data) != expected:
            raise ValueError(f"sample mismatch for block {i}")
        (WORK / f"block{100 * i}.jsonl").write_bytes(data)
