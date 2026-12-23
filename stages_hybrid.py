from error_cases import *
import hybrid_v011 as hy
def pos(pool,k):return pool.index(k)+1 if k in pool else None
def review():
    assert "--execute" not in sys.argv
    validate()
    rows=[]
    for i,x,d,g,r,f,s,h,a in cases():
        scores={}
        for pool in (a,h["dense"]):
            for n,k in enumerate(pool,1):scores[k]=scores.get(k,0)+1/(60+n)
        union=sorted(scores,key=scores.get,reverse=True)
        pool=h["pool"]
        assert pool==union[:30]
        res=hy.call("rerank",model=hy.RANK,query=x["question"],documents=[d[k]["text"][:1600] for k in pool],top_n=len(pool))
        rank=[pool[v["index"]] for v in sorted(res["results"],key=lambda v:-v["relevance_score"])]
        assert rank[:10]==r["refs"]==h["refs"] and set(rank)==set(pool)
        marks=[]
        for k in g:
            reason="miss" if k not in union else "rrf" if k not in pool else "cut" if k not in r["refs"] else "hit"
            marks.append(dict(ref=k,graph=pos(a,k),dense=pos(h["dense"],k),fusion=pos(union,k),rank=pos(rank,k),stage=reason,
                              kept=k in s["kept"],extra=k in r["trace"]["extra"],**d[k]))
        assert len(g)>0
        rows.append(dict(id=i,category=x["question_type"],question=x["question"],date=x["question_date"],gold=x["answer"],answer=r["answer"],first=f,state=s,trace=r["trace"],marks=marks))
    assert len(rows)==50
    (audit/"errors.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
if __name__=="__main__":review()
