import json,inspect
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from ablate_v08 import read,load,chat,refusal
from blind_v08 import rule,normdate
from reader import token_f1
from temporal_v09 import propose,apply
import full_qa as meter,bench_qa10_v2 as api

root=Path("v09/p0")
root.mkdir(exist_ok=True)
meter.ledger=root/"cost.txt"
meter.spent=sum(map(float,meter.ledger.read_text().split())) if meter.ledger.exists() else 0
api.Chat=meter.Budget
items=load()
mb=json.loads(Path("v09/time/guard.json").read_bytes())
rows=[r for r in read("comparison/replay.jsonl") if r["mode"]=="Rerank"]
assert sorted(r["i"] for r in rows)==list(range(1,1534))
arms=["","A","B","C","AB","AC","BC","ABC"]
def run(r):
    i,q,t=r["i"],r["question"],r["reference"]
    rank,docs,target=items[i-1]
    assert rank["question"]==q and str(target)==str(t)
    trace=propose(q,docs,ablation=True,**{k:r[k] for k in list(inspect.signature(propose).parameters)[2:] if k!="ablation"})
    time=int(rank["category"])==2
    assert time==(str(i) in mb)
    preds={a:apply(r["prediction"],r["refs"],trace,a) for a in arms}
    if time:preds["MB"]=mb[str(i)]["mb"]
    scores={r["prediction"]:r["correct"]}
    out={}
    for a,p in preds.items():
        if p not in scores:
            s=rule(dict(question=q,reference=t,prediction=p))
            scores[p]=s if s is not None else int(chat(1,dict(question=q,reference=t,answer=p))[0])
        f=token_f1(p,t)
        out[a or "v08"]=dict(p=p,c=scores[p],r=int(refusal(p)),f=f,n=1 if normdate(t) and normdate(t)==normdate(p) else f)
    return dict(i=i,time=time,q=q,target=t,refs=r["refs"],gold=rank["gold"],trace=trace,out=out)

if __name__=="__main__":
    result=[]
    with ThreadPoolExecutor(10) as pool:
        jobs={pool.submit(run,r):r["i"] for r in rows}
        for j in as_completed(jobs):
            try:result.append(j.result())
            except Exception as e:print(jobs[j],type(e).__name__,str(e)[:100],flush=True)
            if len(result)%200==0:print(len(result),meter.spent,flush=True)
    assert len(result)==1533
    (root/"rows.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in sorted(result,key=lambda x:x["i"])),encoding="utf8")
