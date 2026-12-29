"""Measure query-only embedding tokens uniformly across hot/cold caches."""

import os

from memo_field.qa import EMBED, EMBED_PATH, usage_tokens

from .five100 import LIVE, ROOT, Cached, hp, require


def measure():
    jobs = hp.load(ROOT / "jobs.json")
    sf = Cached(
        os.getenv("MEMO_SILICONFLOW_KEY_FILE") if LIVE else None, 150, ROOT / "sf"
    )
    totals = {}
    for name in sorted({x["name"] for x in jobs}):
        qs = [x["q"] for x in jobs if x["name"] == name]
        tokens = 0
        for i in range(0, len(qs), 64):
            data = sf.post(
                EMBED_PATH, {"model": EMBED, "input": qs[i : i + 64], "dimensions": 512}
            )
            require(
                len(data["data"]) == len(qs[i : i + 64])
                and usage_tokens(data) is not None
            )
            tokens += usage_tokens(data)
        totals[name] = tokens
        print(name, tokens, flush=True)
    hp.save(ROOT / "embed.json", totals)


if __name__ == "__main__":
    measure()
