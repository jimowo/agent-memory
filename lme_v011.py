"""LongMemEval-S paired selection experiments. Offline unless --execute."""
import re, sys, random, time, os, json
from functools import lru_cache
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch
import conditional_v08 as cv
from ablate_v08 import FILTER
import longmem_rc as lm

out=Path("v011")
cats={"multi-session":121,"temporal-reasoning":127,"knowledge-update":72}
arms=["RC2","top10","diverse","events","hybrid"]

def read(file):
    return [json.loads(line) for line in file.read_bytes().splitlines()] if file.exists() else []

def inputs():
    lm.validate()
    data={x["question_id"]:x for x in json.loads(lm.src.read_bytes())
          if not x["question_id"].endswith("_abs") and x["question_type"] in cats}
    assert Counter(x["question_type"] for x in data.values())==cats
    rank={r["id"]:r["refs"] for r in read(lm.root/"graph.jsonl")}
    return data,rank

def excerpts(q,ev,prompt):
    data={str(n):v for n,v in enumerate(ev.values(),1)}
    text=cv.chat(0,dict(question=q,excerpts=data),prompt)[0]
    ids=tuple(s.strip() for s in text.split(","))
    return ids if set(ids)<=data.keys() else (),text

def competition(q,ev):
    ids,_=excerpts(q,ev,cv.COMPETE)
    return ids if len(ids)==len(set(ids))==2 else None

def filtering(q,ev):
    ids,text=excerpts(q,ev,FILTER)
    return ({k:v for n,(k,v) in enumerate(ev.items(),1) if str(n) in ids} if ids else ev),text

def session(k):
    return k.split(":")[0]

def diverse(pool,n=10):
    # Penalize each previously chosen turn from the same session by 12 ranks.
    order={k:i for i,k in enumerate(pool)}
    counts=Counter()
    chosen=[]
    while order and len(chosen)<n:
        k=min(order,key=lambda k:order[k]+12*counts[session(k)])
        chosen.append(k)
        counts[session(k)]+=1
        del order[k]
    return chosen

def words(text):
    return set(re.findall(r"[a-z0-9]+",text.lower()))-set(
        "i my a an the was have has when what where how why that do did it for about in of at to on and is are me with from this".split())

def events(q,d,pool,n=10):
    # Greedy set coverage over question facets, distinct dates and first-person
    # accounts. Suppress near duplicate retellings. Keep original dated text.
    terms=words(q)
    tokens={k:words(d[k]["text"]) for k in pool}
    counts=Counter()
    covered=set()
    days=set()
    chosen=[]
    order={k:i for i,k in enumerate(pool)}
    def score(k):
        w=tokens[k]
        duplicate=max((len(w & tokens[j])/max(1,len(w | tokens[j])) for j in chosen),default=0)
        user=d[k]["text"].startswith("user:")
        return (-order[k]-12*counts[session(k)]+14*user+6*len((w&terms)-covered)
                +5*(d[k]["date"] not in days)+4*bool(re.search(r"\d",d[k]["text"]))-40*duplicate)
    while order and len(chosen)<n:
        k=max(order,key=score)
        chosen.append(k)
        counts[session(k)]+=1
        covered.update(tokens[k])
        days.add(d[k]["date"])
        del order[k]
    return sorted(chosen,key=lambda k:(d[k]["date"],*map(int,k[1:].split(":"))))

class Meter(lm.cr.RunChat):
    def settle(self,bound,r):
        u=r.get("usage",{})
        with lm.cr.lock,(out/("usage_hybrid.jsonl" if sys.argv[1:2]==["hybrid"] else "usage.jsonl")).open("a") as f:
            print(json.dumps([r.get("model"),u.get("prompt_tokens"),u.get("completion_tokens")]),file=f)

@lru_cache(maxsize=1)
def hybrid():
    rows=read(out/"hybrid.jsonl")
    by_id={r["id"]:r["refs"] for r in rows}
    assert len(rows)==len(by_id)==sum(cats.values())
    return by_id

def select(a,x,d,pool):
    if a=="top10":return pool[:10]
    if a=="diverse":return diverse(pool)
    if a=="events":return events(x["question"],d,pool)
    if a=="hybrid":
        return hybrid()[x["question_id"]]
    raise ValueError(a)

def evaluate(a,x,pool):
    d=lm.history(x)
    refs=select(a,x,d,pool)
    assert len(refs)==len(set(refs))<=10
    q=x["question"]+" [Question date: "+x["question_date"]+". I refers to user.]"
    preds,t=lm.infer(q,d,refs)
    p=preds[-1]
    return dict(id=x["question_id"],arm=a,refs=refs,trace=t,answer=p,correct=lm.grade(x,p,False))

def run(selected):
    if not selected:return
    out.mkdir(exist_ok=True)
    data,rank=inputs()
    file=out/"results.jsonl"
    if selected==["hybrid"]:file=out/"answers_hybrid.jsonl"
    todo=[(a,i) for a in selected for i in data]
    random.Random(11).shuffle(todo)
    done={(r["arm"],r["id"]) for r in read(file)}
    for attempt in range(5):
        pending=[k for k in todo if k not in done]
        if not pending:return
        workers=max(4,int(os.getenv("LME_WORKERS","32"))//(attempt+1))
        with ThreadPoolExecutor(workers) as pool,file.open("a",encoding="utf8") as f:
            jobs={pool.submit(evaluate,a,data[i],rank[i]):(a,i) for a,i in pending}
            failures=0
            for j in as_completed(jobs):
                try:r=j.result()
                except Exception as e:
                    failures+=1
                    print(jobs[j],type(e).__name__,str(e)[:80],flush=True)
                    if failures>=30 or str(e).endswith(("401","402","403")):
                        for z in jobs:z.cancel()
                        raise
                    continue
                print(json.dumps(r),file=f,flush=True)
                done.add(jobs[j])
                if len(done)%20==0:print(time.strftime("%H:%M:%S"),len(done),flush=True)
    assert set(todo)<=done

if __name__=="__main__":
    with patch.object(cv,"competition",competition),patch.object(cv,"filter_refs",filtering),patch.object(lm.api,"Chat",Meter):
        selected=[a for a in arms[1:] if a in sys.argv] or arms[1:]
        run([a for a in selected if a!="hybrid"])
        if "hybrid" in selected:run(["hybrid"])
