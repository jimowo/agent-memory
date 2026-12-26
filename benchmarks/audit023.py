"""Recompute the released aggregates using only the anonymized per-item metrics."""

from math import comb

from .blind023 import MODES, read
from .score023 import OUT, load, summary


def discordant_p(gain, loss):
    n = gain + loss
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(gain, loss) + 1)) / 2**n)


def audit():
    for name, size, modes in (("qa", 100, (*MODES, "ask")), ("locks", 34, MODES)):
        rows = read(OUT / (name + ".jsonl"))
        if len(rows) != size or len({r["id"] for r in rows}) != size:
            raise ValueError("incomplete or duplicate cases")
        result = summary(rows, modes)
        if result != load(OUT / (name + ".json")):
            raise ValueError("aggregate mismatch")
        print(name, size)
        for key, paired in result["paired"].items():
            gain, loss = len(paired["gain"]), len(paired["loss"])
            print(
                key, gain, loss, "exact two-sided p", round(discordant_p(gain, loss), 5)
            )
        for label, subset in (
            (
                [
                    (t, [r for r in rows if r["type"] == t])
                    for t in ("bridge", "comparison")
                ]
            )
            if name == "qa"
            else [
                ("up to five facts", [r for r in rows if r["facts"] <= 5]),
                ("6-15 facts", [r for r in rows if 5 < r["facts"] <= 15]),
                ("over 15 facts", [r for r in rows if r["facts"] > 15]),
            ]
        ):
            print(label, len(subset), [sum(r[m]["win"] for r in subset) for m in modes])


if __name__ == "__main__":
    audit()
