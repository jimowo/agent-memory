"""Frozen v0.11 inputs, no new embedding calls."""
import sys,json,random,os
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
from unittest.mock import patch
import hybrid_v011 as h
from freeze_hybrid import validate,audit,out,read,lm,cats,sha
root=Path("v012")
negfiles=[audit/f for f in ["hybrid.jsonl","negative.jsonl"]]
def inputs():
    validate()
    root.mkdir(exist_ok=True)
    snapshot=root/"negative_inputs.json"
    hashes={p.as_posix():sha(p) for p in negfiles}
    if not snapshot.exists():snapshot.write_text(json.dumps(hashes,indent=2))
    assert hashes==json.loads(snapshot.read_bytes())
    data={x["question_id"]:x for x in json.loads(lm.src.read_bytes()) if x["question_id"].endswith("_abs") or x["question_type"] in cats}
    assert Counter("abs" if i.endswith("_abs") else x["question_type"] for i,x in data.items())==dict(cats,abs=30)
    graph={r["id"]:r["refs"] for r in read(lm.root/"graph.jsonl")}
    old={r["id"]:r for r in read(out/"hybrid.jsonl")+read(negfiles[0])}
    baseline={r["id"]:r for r in read(out/"answers_hybrid.jsonl")+read(negfiles[1])}
    assert data.keys()==old.keys()==baseline.keys()
    assert all(old[i]["refs"]==baseline[i]["refs"] for i in data)
    return data,graph,old,baseline

def protected(graph,dense):
    # Keep frozen first 30. Reserve up to 14 dense-only and 6 graph-only
    # in the total 50, then backfill in original RRF order.
    scores={}
    for branch in (graph,dense):
        for j,k in enumerate(branch,1):scores[k]=scores.get(k,0)+1/(60+j)
    order=sorted(scores,key=scores.get,reverse=True)
    keep=set(order[:30])
    for branch,other,n in [(dense,set(graph),14),(graph,set(dense),6)]:
        keep.update([k for k in branch if k not in other][:n])
    for k in order:
        if len(keep)>=50:break
        keep.add(k)
    return [k for k in order if k in keep]

def rank(q,d,pool):
    r=h.call("rerank",model=h.RANK,query=q,documents=[d[k]["text"][:1600] for k in pool],top_n=len(pool))
    order=sorted(r["results"],key=lambda v:-v["relevance_score"])
    assert sorted(v["index"] for v in order)==list(range(len(pool)))
    return [pool[v["index"]] for v in order]

def build():
    data,g,old,_=inputs()
    path=root/"ranks.jsonl"
    existing={r["id"]:r for r in read(path)}
    verify="--verify" in sys.argv
    if verify:assert "--execute" not in sys.argv and existing.keys()==data.keys()
    def one(i):
        x=data[i]
        d=lm.history(x)
        pool=protected(g[i],old[i]["dense"])
        assert pool[:30]==old[i]["pool"] and len(pool)==50
        a=rank(x["question"],d,pool[:30])
        assert a[:10]==old[i]["refs"]
        b=rank(x["question"],d,pool)
        return dict(id=i,pool=pool,original=a,expanded=b)
    with patch.object(h,"out",root),ThreadPoolExecutor(10) as ex,path.open("r" if verify else "a") as f:
        jobs=[ex.submit(one,i) for i in data if verify or i not in existing]
        for n,j in enumerate(as_completed(jobs),1):
            r=j.result()
            if verify:assert r==existing[r["id"]]
            else:print(json.dumps(r),file=f,flush=True)
            if n%50==0:print(n,flush=True)
if __name__=="__main__":build()
