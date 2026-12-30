"""Offline router experiment. No reader, judge, embedding, or network calls."""

import json
import random
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations, pairwise
from math import sqrt
from statistics import fmean

from .dual101 import frozen
from .score_omni101 import MODES, OUT, b, points

DEST = OUT.parent / "route101"
NAMES = ("beam", "locomo")


def load():
    base = frozen()
    extra = {
        v["uid"]: v["3_3"]["extra"]
        for v in map(
            json.loads,
            (OUT.parent / "consistency101/labels.jsonl").read_text("utf8").splitlines(),
        )
    }
    emb = b.hp.load(OUT.parent / "five100/embedding.json")
    data = []
    for r in map(json.loads, (OUT / "labels.jsonl").read_text("utf8").splitlines()):
        uid = r["id"]
        a = base[uid]
        name = r["name"]
        assert a["name"] == name and str(a["cat"]) == str(r["cat"])
        cost = {}
        for m in MODES:
            v = a["default" if m == "rc" else m]
            cost[m] = v["reader"] + v["rank"]
            if m not in ("classic", "graph"):
                cost[m] += emb[name] / (400 if name == "beam" else 1540)
            if m == "rc":
                cost[m] += extra[uid]
        data.append(
            {
                "id": uid,
                "name": name,
                "group": uid.rsplit("_", 1)[0],
                "cat": r["cat"],
                "scores": {m: points(r, m) for m in MODES},
                "cost": cost,
            }
        )
    assert Counter(x["name"] for x in data) == {"beam": 400, "locomo": 1540}
    assert len({x["id"] for x in data}) == 1940
    return data


def best(rows, modes=MODES):
    return min(
        modes,
        key=lambda m: (
            -round(fmean(r["scores"][m] for r in rows), 12),
            sum(r["cost"][m] for r in rows),
        ),
    )


def features(question):
    words = re.findall(r"\w+|[?.,:]", question.casefold())
    words = [re.sub(r"\d+", "#", w) for w in words]
    words = ["^", *words, "$"]
    counts = Counter(words + [" ".join(pair) for pair in pairwise(words)])
    norm = sqrt(sum(v * v for v in counts.values()))
    return {k: v / norm for k, v in counts.items()}


def kernel(questions):
    import numpy as np

    index = defaultdict(list)
    gram = np.ones((len(questions), len(questions)))
    for i, q in enumerate(questions):
        for k, v in features(q).items():
            index[k].append((i, v))
    for items in index.values():
        ids, values = zip(*items, strict=True)
        gram[np.ix_(ids, ids)] += np.outer(values, values)
    return gram


def train_only(k, train, test, targets):
    import numpy as np

    # Kernel ridge, all target columns use the same fixed regularizer.
    fit = k[np.ix_(train, train)] + 2 * np.eye(len(train))
    return k[np.ix_(test, train)] @ np.linalg.solve(fit, targets[train])


def predict(data):
    import numpy as np

    jobs = {b.ident(x): x for x in b.hp.load(b.ROOT / "jobs.json")}
    qs = [jobs[r["id"]]["q"] for r in data]
    assert all(jobs[r["id"]]["group"] == r["group"].replace("_", "") for r in data)
    from .dual101 import original

    replies = [original(jobs[r["id"]], "graph")["answer"] for r in data]
    k = kernel(qs)
    cascade_kernel = k + kernel(replies) - 1
    targets = np.array(
        [[x[m] for x in (r["scores"], r["cost"]) for m in MODES] for r in data]
    )
    result = {}
    for group in sorted({r["group"] for r in data}):
        test = [i for i, r in enumerate(data) if r["group"] == group]
        name = data[test[0]]["name"]
        train = [i for i, r in enumerate(data) if r["group"] != group]
        local = [i for i in train if data[i]["name"] == name]
        bycat = defaultdict(list)
        for i in local:
            bycat[data[i]["cat"]].append(data[i])
        types = {c: best(v) for c, v in bycat.items()}
        anchor = best([data[i] for i in local])
        pooled = train_only(k, train, test, targets)
        domain = train_only(k, local, test, targets)
        cascade = train_only(cascade_kernel, train, test, targets)
        for i, p, d, c in zip(test, pooled, domain, cascade, strict=True):
            r = data[i]

            def pick(values, penalty=0):
                return MODES[
                    np.argmax(values[:5] - penalty * np.maximum(values[5:], 0))
                ]

            winner = pick(d)
            result[r["id"]] = {
                "type_cv": types.get(r["cat"], anchor),
                "text": pick(p),
                "domain": winner,
                "safe": winner
                if d[MODES.index(winner)] - d[MODES.index(anchor)] >= 0.10
                else anchor,
                "budget": pick(p, 1e-6),
                "cascade": pick(c),
            }
    return result


def metric(rows, choices, ref):
    values = [r["scores"][m] for r, m in zip(rows, choices, strict=True)]
    diffs = [s - r["scores"][ref] for r, s in zip(rows, values, strict=True)]
    losses = [r["id"] for r, d in zip(rows, diffs, strict=True) if d < 0]
    return {
        "score": round(100 * fmean(values), 5),
        "tokens": round(
            fmean(r["cost"][m] for r, m in zip(rows, choices, strict=True)), 2
        ),
        "gains": sum(d > 0 for d in diffs),
        "losses": len(losses),
        "lost_points": round(-sum(d for d in diffs if d < 0), 4),
        "full_lost": sum(
            r["scores"][ref] == 1 and s < 1 for r, s in zip(rows, values, strict=True)
        ),
        "zeroed": sum(
            r["scores"][ref] == 1 and s == 0 for r, s in zip(rows, values, strict=True)
        ),
        "mix": dict(Counter(choices)),
    }


def summarize(data, cv):
    assert set(cv) == {r["id"] for r in data}
    out = {}
    decisions = []
    for name in NAMES:
        rows = [r for r in data if r["name"] == name]
        ref = best(rows)
        cats = {
            c: best([r for r in rows if r["cat"] == c])
            for c in sorted({r["cat"] for r in rows})
        }
        strategies = {m: [m] * len(rows) for m in MODES}
        strategies.update(
            oracle=[best([r]) for r in rows], type_oracle=[cats[r["cat"]] for r in rows]
        )
        for key in ("type_cv", "text", "domain", "safe", "budget", "cascade"):
            strategies[key] = [cv[r["id"]][key] for r in rows]
        results = {k: metric(rows, v, ref) for k, v in strategies.items()}
        route = results["cascade"]
        route["upgrades"] = len(rows) - route["mix"].get("graph", 0)
        route["tokens"] = round(
            fmean(
                r["cost"][m] + (0 if m == "graph" else r["cost"]["graph"])
                for r, m in zip(rows, strategies["cascade"], strict=True)
            ),
            2,
        )
        ceiling = {}
        for size in range(2, 5):
            combos = []
            for modes in combinations(MODES, size):
                v = metric(rows, [best([r], modes) for r in rows], ref)
                combos.append((v["score"], -v["tokens"], modes))
            score, cost, modes = max(combos, key=lambda x: x[:2])
            ceiling[str(size)] = {"modes": list(modes), "score": score, "tokens": -cost}
        for key in ("text", "domain", "safe", "budget", "cascade"):
            diffs = defaultdict(list)
            for r, m in zip(rows, strategies[key], strict=True):
                diffs[r["group"]].append(r["scores"][m] - r["scores"][ref])
            groups = [(len(v), sum(v)) for v in diffs.values()]
            rng = random.Random(101)
            samples = []
            for _ in range(10000):
                batch = rng.choices(groups, k=len(groups))
                samples.append(
                    100 * sum(v for _, v in batch) / sum(n for n, _ in batch)
                )
            samples.sort()
            results[key]["paired"] = {
                "interval": [round(samples[i], 3) for i in (249, 9749)]
            }
        for i, r in enumerate(rows):
            picks = {k: v[i] for k, v in strategies.items() if k not in MODES}
            decisions.append(
                {
                    "id": r["id"],
                    "cat": r["cat"],
                    "ref": ref,
                    "picks": picks,
                    "delta": {
                        k: round(r["scores"][m] - r["scores"][ref], 6)
                        for k, m in picks.items()
                    },
                }
            )
        out[name] = {
            "ref": ref,
            "type_map": cats,
            "strategies": results,
            "subset_oracles": ceiling,
            "all_five_tokens": round(sum(results[m]["tokens"] for m in MODES), 2),
        }
    return out, decisions


if __name__ == "__main__":
    data = load()
    path = DEST / "routes.jsonl"
    if "--fit" in sys.argv:
        cv = predict(data)
    else:
        cv = {
            v["id"]: v["picks"]
            for v in map(json.loads, path.read_text("utf8").splitlines())
        }
    report, decisions = summarize(data, cv)
    if "--fit" in sys.argv:
        DEST.mkdir(exist_ok=True)
        path.write_text(
            "".join(json.dumps(v) + "\n" for v in decisions),
            encoding="utf8",
            newline="\n",
        )
        (DEST / "summary.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n"
        )
    else:
        assert report == b.hp.load(DEST / "summary.json")
    for name, obj in report.items():
        print(name, obj["ref"])
        for k, v in obj["strategies"].items():
            print(
                k,
                v["score"],
                v["tokens"],
                v["gains"],
                v["losses"],
                v.get("paired", {}).get("interval"),
            )
        print(obj["subset_oracles"])
