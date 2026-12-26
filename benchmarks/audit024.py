"""Verify published RC24 metrics without credentials or source snapshots."""

from .audit023 import discordant_p
from .score023 import summary
from .score024 import OUT, load, read


def audit():
    for name, baseline, target, size in (
        ("qa", "graph", "atomic", 100),
        ("locks", "typed", "combined", 34),
    ):
        rows = read(OUT / (name + ".jsonl"))
        prior = read(OUT.parent / "v023" / (name + ".jsonl"))
        if len({r["id"] for r in rows}) != size or len(rows) != size:
            raise ValueError("incomplete sample")
        for row, old in zip(rows, prior, strict=True):
            if row["id"] != old["id"] or any(
                row["baseline"][k] != old[baseline][k] for k in ("all", "win")
            ):
                raise ValueError("baseline drift")
        modes = [k for k, v in rows[0].items() if isinstance(v, dict)]
        calculated = summary(rows, modes)
        if calculated != load(OUT / (name + ".json")):
            raise ValueError("metrics mismatch")
        for mode in modes:
            t = calculated["totals"][mode]
            print(name, mode, t["all"], t["win"], t["total_tokens"])
        pair = calculated["paired"]["baseline->" + target]
        print("paired exact p", discordant_p(len(pair["gain"]), len(pair["loss"])))
    cost = load(OUT / "cost.json")
    if cost["prompt_tokens"] + cost["completion_tokens"] != cost["total_tokens"]:
        raise ValueError("usage mismatch")
    print(cost)


if __name__ == "__main__":
    audit()
