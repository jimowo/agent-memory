"""Prepare a local copy of the HF datasets-server rows response, without network I/O."""

import argparse
import hashlib
import json
from pathlib import Path

from .blind023 import BASE


def prepare(text):
    # Text extraction can expand an embedded quote entity in the title I"s
    # and split three inline markup boundaries. Keep every example in order.
    text = text.replace('","I"s"]', '","I\\"s"]').replace("\n", " ")
    rows = json.loads(text)["rows"]
    if [x["row_idx"] for x in rows] != list(range(100)) or any(
        x["truncated_cells"] for x in rows
    ):
        raise ValueError("expected validation rows 0-99 without truncation")
    return "".join(
        json.dumps(x["row"], ensure_ascii=False, separators=(",", ":")) + "\n"
        for x in rows
    ).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    text = parser.parse_args().source.read_text(encoding="utf8")
    data = prepare(text)
    digest = hashlib.sha256(data).hexdigest().upper()
    if digest not in Path("benchmarks/protocol023.md").read_text(encoding="utf8"):
        raise ValueError(f"input differs from frozen snapshot: {digest}")
    BASE.mkdir(exist_ok=True, parents=True)
    (BASE / "qa.jsonl").write_bytes(data)


if __name__ == "__main__":
    main()
