"""Synthetic Chinese development cases. IDs are assigned only after shuffling."""

import random
from pathlib import Path


def corpus():
    here = Path(__file__).parent
    docs = []
    questions = []
    for line in (here / "engineering_zh.tsv").read_text(encoding="utf8").splitlines():
        q, positive, *negative = line.split("\t")
        questions.append((q, {positive}))
        docs.extend([positive, *negative])
    for line in (
        (here / "engineering_pairs.tsv").read_text(encoding="utf8").splitlines()
    ):
        ids, q = line.split("\t")
        questions.append(
            (q, set.union(*(questions[int(i) - 1][1] for i in ids.split(","))))
        )
    if len(set(docs)) != len(docs) or len(questions) != 40:
        raise ValueError("invalid fixtures")
    random.Random(21).shuffle(docs)
    return (
        docs,
        [q for q, g in questions],
        [{docs.index(t) for t in g} for q, g in questions],
    )
