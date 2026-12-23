"""Replay current memo-field QA logic strictly offline."""
import json,sys
from pathlib import Path
import regress_v08 as run
from conditional_v08 import read,load,modes,root
from concurrent.futures import ThreadPoolExecutor
assert "--execute" not in sys.argv
run.items=load()
run.original={(j["i"],j["mode"]):j for j in read("v07/answers.jsonl")}
run.frozen={(j["i"],j["answer"]):j["final"] for j in read("v08/scores.jsonl")}
run.pilot={j["i"] for j in json.loads((root/"pilot.json").read_bytes())}
previous={(j["i"],j["mode"]):j for j in read(root/"regression.jsonl")}
with ThreadPoolExecutor(6) as pool:
    rows=list(pool.map(run.run,[(i,m) for i in range(1,1534) for m in modes]))
for r in rows:
    prev=previous[r["i"],r["mode"]]
    assert (r["prediction"],r["correct"])==(prev["prediction"],prev["correct"])
Path("comparison/replay.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
print(len(rows))
