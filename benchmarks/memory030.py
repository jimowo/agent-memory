"""Cross-run RSI replay. Never invokes providers or applies a ranking policy."""

import argparse
import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from . import rsi
from .experiment_store import ROOT, digest, hypothesis, journal, require

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "v030"
FROZEN = HERE / "results" / "v029"


def sha(file):
    return rsi.fingerprint(file.read_bytes().replace(b"\r\n", b"\n"))


def verify_inputs():
    files = json.loads((OUT / "sources.json").read_bytes())
    require(all(sha(HERE.parent / name) == value for name, value in files.items()))
    return files


def archive(folder=ROOT, reports=rsi.OUTPUT):
    from .audit029 import audit

    files = verify_inputs()
    metrics = audit()
    require(
        metrics == json.loads((FROZEN / "summary.json").read_bytes())
        and not metrics["promote"]
    )
    with redirect_stdout(StringIO()):
        source = rsi.run(reports)
    report = json.loads(source.read_bytes())
    require(report["promotion"] is False)
    ranking = hypothesis(
        "ranking",
        "task_adaptive",
        {"explore": 0.05, "half_life": 90, "warmup": 0, "tail": 4, "trim": 2},
        code=files["memo_field/adaptive.py"],
        protocol=sha(HERE / "protocol029.md"),
        inputs=digest([sha(FROZEN / (ds + ".jsonl")) for ds in ("beam", "lme")]),
        evidence=sha(HERE / "results/v028/paired.jsonl"),
    )

    def cases(field):
        return [
            f"{ds}:{i}" for ds in ("lme", "beam") for i in metrics[ds]["all"][field]
        ]

    calls = metrics["live"].values()
    records = []
    for rnd in report["rounds"]:
        for c in rnd:
            spec = hypothesis(
                "retrieval",
                "alias_fallback",
                {"first": c["first"], "fallback": c["fallback"]},
                code=report["controller_sha256"],
                inputs=report["policy"]["sha256_lf"],
                protocol=sha(rsi.POLICY),
                evidence=report["policy"]["sha256_lf"],
            )
            records.append(
                {
                    "spec": spec,
                    "source": "v026",
                    "source_hash": sha(source),
                    "decision": c["status"],
                    "failures": c["reasons"],
                    "losses": [f"hotpot:{n}" for n in c["feedback"]["guard"]],
                    "gains": [
                        f"hotpot:{n}"
                        for n in c["paired"]["semantic"]["gain"]
                        if n not in c["feedback"]["guard"]
                    ],
                    "budget": {
                        "extra_calls": report["plan"]["max_extra_calls"],
                        "extra_tokens": report["plan"]["max_extra_tokens"],
                    },
                }
            )
    records.append(
        {
            "spec": ranking,
            "source": "v029",
            "source_hash": sha(FROZEN / "summary.json"),
            "decision": "reject",
            "failures": ["multi_session_loss", "preference_loss", "new_wrong"],
            "losses": cases("lost"),
            "gains": cases("gained"),
            "budget": {
                "calls": sum(x["attempts"] for x in calls),
                "tokens": sum(x["tokens"] for x in calls),
            },
        }
    )
    with journal(folder) as store:
        return [store.record(**record) for record in records]


def plan(folder=ROOT, reports=rsi.OUTPUT):
    verify_inputs()
    with journal(folder) as store:
        roots = [
            r
            for r in store.history()
            if r["parent"] is None and r["decision"] == "reject"
        ]
        frozen_ids = json.loads((OUT / "parents.json").read_bytes())
        selected = {r["id"]: r for r in roots if r["id"] in frozen_ids}
        require(len(selected) == len(frozen_ids) == 4)
        roots = [selected[key] for key in frozen_ids]
        for r in roots:
            path = (
                FROZEN / "summary.json"
                if r["source"] == "v029"
                else reports / (r["source_hash"][:20] + ".json")
            )
            require(sha(path) == r["source_hash"])
        (root,) = [r for r in roots if r["source"] == "v029"]
        old = root["spec"]
        checks = [store.propose(r["spec"], r["id"]) for r in roots]
        require(all(c["decision"] == "blocked_duplicate" for c in checks))
        trials = []
        for failure, action, params in [
            ("multi_session_loss", "append_if_missing", {"replace": False, "extra": 1}),
            (
                "preference_loss",
                "preserve_confirmed_constraints",
                {"trim": 2, "keep_confirmed": True},
            ),
        ]:
            if failure not in root["failures"]:
                continue
            spec = hypothesis(
                "ranking",
                action,
                params,
                **{k: old[k] for k in ("code", "inputs", "protocol", "evidence")},
            )
            # This is the frozen v0.30 plan, not a fresh authorization to run it.
            existing = next(
                (
                    item
                    for item in store.history(strategy=spec["strategy"])
                    if item["parent"] == root["id"]
                    and item["spec"] == spec
                    and item["decision"] == "proposed"
                ),
                None,
            )
            trials.append(existing or store.propose(spec, root["id"]))
        return {
            "frozen": "d0b4933d229589596a618ee72053de705c8faaa6",
            "parent": root["id"],
            "source": root["source_hash"],
            "rejected": [
                {"id": c["id"], "parent": c["parent"], "decision": c["decision"]}
                for c in checks
            ],
            "next": [
                {
                    "id": t["id"],
                    "action": t["spec"]["action"],
                    "decision": t["decision"],
                }
                for t in trials
            ],
            "losses": root["losses"],
            "gains": root["gains"],
            "provider_calls": 0,
            "promotion": False,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["archive", "plan", "history", "verify"])
    for option in ("component", "failure", "strategy"):
        parser.add_argument("--" + option)
    args = parser.parse_args()
    if args.command == "archive":
        data = archive()
    elif args.command == "history":
        with journal() as store:
            data = store.history(
                component=args.component, failure=args.failure, strategy=args.strategy
            )
    elif args.command == "verify":
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "journal"
            reports = Path(tmp) / "reports"
            archive(folder, reports)
            data = plan(folder, reports)
        require(data == json.loads((OUT / "summary.json").read_bytes()))
    else:
        data = plan()
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
