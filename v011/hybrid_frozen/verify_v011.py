"""Offline replay of all CloseRouter calls, including the frozen reference arm."""
from lme_v011 import (read, out, inputs, lm, evaluate, cv, patch, competition,
                      filtering, ThreadPoolExecutor, arms)
import sys

def verify():
    assert "--execute" not in sys.argv
    data,g=inputs()
    lm.rank=g
    base={r["id"]:r for r in read(lm.root/"results.jsonl")}
    raw=read(out/"results.jsonl")+read(out/"answers_hybrid.jsonl")
    keys={(r["arm"],r["id"]) for r in raw}
    assert len(keys)==len(raw)
    if "--partial" not in sys.argv:
        assert keys=={(a,i) for i in data for a in arms[1:]}
    def baseline(i):
        assert lm.evaluate(data[i])==base[i],i
    def replay(r):
        i=r["id"]
        assert evaluate(r["arm"],data[i],g[i])==r,(i,r["arm"])
    with ThreadPoolExecutor(10) as workers:
        list(workers.map(baseline,data))
        print("RC2",len(data),flush=True)
        with patch.object(cv,"competition",competition),patch.object(cv,"filter_refs",filtering):
            list(workers.map(replay,raw))
    print("Verified new rows",len(raw))
if __name__=="__main__":verify()
