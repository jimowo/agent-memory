from run_p0 import items,rows,read,json,Path,meter,ThreadPoolExecutor,refusal
from temporal_v09 import resolve
root=Path("v09/gated")
root.mkdir(exist_ok=True)
meter.ledger=root/"cost.txt"
meter.spent=sum(map(float,meter.ledger.read_text().split())) if meter.ledger.exists() else 0
docs={r["conversation"]:d for r,d,_ in items}
old={r["i"]:r for r in read("v09/p0/rows.jsonl")}
neg=json.loads(Path("v08/conditional/neg.json").read_bytes())

def evaluate(r,strict='independent'):
    i=r.get("i")
    d=items[i-1][1] if i else docs[r["conversation"]]
    refs=r["refs"] if i else list(r["ev"])
    if not i:assert all(d[k]==v for k,v in r["ev"].items())
    p,t=resolve(r["question"],d,refs,r,strict=strict)
    a=t["candidate"]
    if i:
        o=old[i]["out"]
        expected=o["ABC"] if o["AC"]["r"] else o["AC"]
        assert a==expected["p"] and (not t.get("extra") or o["AC"]["r"])
        c=[o["v08"]["c"],expected["c"],expected["c"] if p==a else 0]
    else:c=[0]*3
    return dict(i=i,question=r["question"],refs=refs,time=old[i]["time"] if i else None,
                answers=[r["prediction"],a,p],correct=c,trace=t)

if __name__=="__main__":
    with ThreadPoolExecutor(8) as pool:
        from functools import partial
        for strict,suffix in [(True,""),("context","_context"),("independent","_independent")]:
          for name,sample in [("negative",neg),("positive",rows)]:
            res=list(pool.map(partial(evaluate,strict=strict),sample))
            (root/(name+suffix+".jsonl")).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in res),encoding="utf8")
            print(name,len(res),sum("extra" in r["trace"] for r in res),meter.spent)
