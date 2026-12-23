from gated_v09 import meter,docs,read,json,Path,ThreadPoolExecutor,neg,refusal
from conditional_v08 import negative,Field
from temporal_v09 import resolve
from concurrent.futures import as_completed
from collections import Counter
import sys
root=Path("v010")
root.mkdir(exist_ok=True)
meter.ledger=root/("retry_neg.txt" if "--neg" in sys.argv else "retry_main.txt")
meter.spent=sum(map(float,meter.ledger.read_text().split())) if meter.ledger.exists() else 0

def collect():
    file=root/"inputs.json"
    if file.exists():return json.loads(file.read_bytes())
    cases=[]
    for idx,s in enumerate(json.loads(Path("locomo10.json").read_bytes()),1):
        f=Field(":memory:","benchmark","locomo")
        try:
            for n,(k,d) in enumerate(docs[idx].items(),1):
                f.remember(d["text"],key=f"turnid{n}",source=k,session="session_"+k[1:].split(":")[0],reference_date=d["date"])
            for n,x in enumerate(s["qa"]):
                if int(x["category"])!=5:continue
                q=x["question"]
                ev={h["source"]:docs[idx][h["source"]] for h in f.recall(q,limit=10)["hits"][:5]}
                cases.append(dict(id=f"N{idx}-{n}",question=q,conversation=idx,ev=ev))
        finally:f.db.close()
        print(idx,len(cases),flush=True)
    assert len(cases)==446
    for r in neg:
        assert any(all(x[k]==v for k,v in r.items() if k in x) for x in cases)
    file.write_text(json.dumps(cases))
    return cases

def base(x):
    r=negative(x)
    refs=list(x["ev"])
    pred,t=resolve(x["question"],docs[x["conversation"]],refs,r,"independent")
    return dict(**x,refs=refs,pred=pred,t=t,initial=r["prediction"])

def batch(sample,fn,name):
    file=root/(name+".jsonl")
    done={r["id"] for r in read(file)} if file.exists() else set()
    with ThreadPoolExecutor(16) as pool,file.open("a",encoding="utf8") as f:
        jobs={pool.submit(fn,r):r["id"] for r in sample if r["id"] not in done}
        for fut in as_completed(jobs):
            try:r=fut.result()
            except Exception as e:
                print(jobs[fut],type(e).__name__,str(e)[:70],flush=True)
                continue
            print(json.dumps(r),file=f,flush=True)
            done.add(r["id"])
            if len(done)%30==0:print(name,len(done),meter.spent,flush=True)
    assert len(done)==len(sample)
if __name__=="__main__":batch(collect(),base,"baseline")
