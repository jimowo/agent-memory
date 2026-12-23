"""Verify frozen scores, or replay the packaged liteFTP reader from local model caches."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys

from .__main__ import RESULTS, ROOT, workspace


def verify():
    frozen = RESULTS / "v015/frozen"
    raw = (frozen / "sha256.json").read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != "ba5ca7b6088af9e6415af76b789fa20b31a118d2798ef8e8ea70a846014a79f7"
    ):
        raise ValueError("v0.14 manifest changed")
    manifest = json.loads(raw)
    for name, digest in manifest.items():
        if hashlib.sha256((frozen / name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    for name, size, correct in (("long", 500, 468), ("beam", 200, 103)):
        rows = [
            json.loads(line)
            for line in (frozen / "liteFTP.jsonl").read_bytes().splitlines()
        ]
        expected = {
            r["id"]: (r["answer"], r["score"]) for r in rows if r["dataset"] == name
        }
        actual = {}
        for line in (
            (RESULTS / "v014" / name / "results.jsonl").read_bytes().splitlines()
        ):
            r = json.loads(line)
            actual[r["id"]] = (r["answers"]["liteFTP"], r["correct"]["liteFTP"])
        if (
            len(rows) != 700
            or actual != expected
            or len(actual) != size
            or sum(v for _, v in actual.values()) != correct
        ):
            raise ValueError(name)
        print(f"{name} liteFTP {correct}/{size} verified", flush=True)


def replay():
    # Run legacy data adapters in isolation. Only the reader comes from the current package.
    with workspace() as work:
        for filename in ("lme_s.json", "beam100.parquet"):
            if not (work / ".cache" / filename).is_file():
                raise SystemExit(f"Missing .cache/{filename}")
        shutil.copytree(
            ROOT / "memo_field",
            work / "rc_package",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        subprocess.run(
            [sys.executable, "-X", "utf8", "-c", REPLAY], cwd=work, check=True
        )


REPLAY = """
from rc_package.liteftp import refine
from beam_v014 import dataset
import optimize_v014 as m

def chat(payload,prompt):
    return m.lm.api.chat(0,payload,prompt)[0]

with m.patch.object(m.lm.api,"Chat",m.Meter):
    for name in ["long","beam"]:
        folder=m.out/name
        rows=m.index(folder/"results.jsonl")
        if name=="long":
            data,bases,_=m.inputs()
        else:
            data=dataset()
            ranks=m.index(folder/"ranks.jsonl")
        if rows.keys()!=data.keys():
            raise ValueError(name)
        for i,x in data.items():
            row=rows[i]
            m.local.calls=[]
            m.local.folder=folder
            if name=="long":
                order,refs,prior,trace=bases[i]
            else:
                order=ranks[i]["order"]
                refs=order[:m.depth(x["question"])]
                prior,trace=row["answers"]["B"],row["trace"]
            result=refine(x["question"],x["question_date"],m.lm.history(x),order,refs,prior,trace=trace,chat=chat)
            if (result["answer"]!=row["answers"]["liteFTP"] or result["scan"]!=row["lite_scan"]
                    or len(m.local.calls)!=row["expense"]["liteFTP"][0]):
                raise ValueError((name,i))
        print(name,len(rows),"liteFTP reader outputs and call counts matched",flush=True)
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    verify()
    if args.replay:
        replay()
