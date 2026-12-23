import json,hashlib,re
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from bench_longmemeval import Field,event_day,terms
root=Path("v010/longmem")
root.mkdir(exist_ok=True)
src=Path(".cache/lme_s.json")
def history(x):
    d={}
    for n,(ss,stamp) in enumerate(zip(x["haystack_sessions"],x["haystack_dates"],strict=True)):
        day=event_day(stamp,None)
        assert day
        i=0
        for t in ss:
            text=t['role']+": "+t['content']
            for j in range(0,len(text),15000):
                d[f"D{n}:{i}"]=dict(date=day,text=text[j:j+15000].strip())
                i+=1
    return d
def retrieve(x):
    d=history(x)
    f=Field(":memory:","eval","longmemeval")
    try:
        for k,v in d.items():
            s,i=k[1:].split(":")
            f.remember(v["text"],session=s,source=s,key=f"turn{s}x{i}x0",reference_date=v["date"])
        q=x["question"]
        if len(terms(q,True))>64:q=" ".join(terms(q,True)[:64])
        hits=f.recall(q,limit=50,mode="graph")["hits"]
        keys=list(d)
        refs=[keys[h["id"]-1] for h in hits]
        assert all(d[k]["text"]==h["body"] for k,h in zip(refs,hits))
        return dict(id=x["question_id"],refs=refs)
    finally:f.db.close()
if __name__=="__main__":
    a=json.loads(src.read_bytes())
    assert len(a)==len(set(x["question_id"] for x in a))==500
    dest=root/"graph.jsonl"
    done={r["id"] for r in map(json.loads,dest.read_bytes().splitlines())} if dest.exists() else set()
    import random
    random.Random(1010).shuffle(a)
    with ProcessPoolExecutor(5) as pool,dest.open("a") as f:
        for r in pool.map(retrieve,[x for x in a if x["question_id"] not in done]):
            print(json.dumps(r),file=f,flush=True)

