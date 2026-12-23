import hybrid_v011 as h
import lme_v011 as v
from freeze_hybrid import audit,validate
from lme_v011 import lm,read,patch,cv,competition,filtering,Meter,json,sys,ThreadPoolExecutor
def run():
    validate()
    audit.mkdir(exist_ok=True)
    data={x["question_id"]:x for x in json.loads(lm.src.read_bytes()) if x["question_id"].endswith("_abs")}
    assert len(data)==30
    graph={r["id"]:r["refs"] for r in read(lm.root/"graph.jsonl")}
    base={r["id"]:r for r in read(lm.root/"results.jsonl")}
    with patch.object(h,"inputs",lambda:(data,graph)),patch.object(h,"out",audit):h.build()
    ranks={r["id"]:r for r in read(audit/"hybrid.jsonl")}
    assert ranks.keys()==data.keys()
    path=audit/"negative.jsonl"
    done={r["id"]:r for r in read(path)}
    def answer(i):
        x=data[i]
        refs=ranks[i]["refs"]
        q=x["question"]+" [Question date: "+x["question_date"]+". I refers to user.]"
        preds,t=lm.infer(q,lm.history(x),refs)
        p=preds[-1]
        return dict(id=i,category=x["question_type"],question=x["question"],target=x["answer"],refs=refs,
                    trace=t,answer=p,correct=lm.grade(x,p,True),rc2=base[i]["answers"]["RC2"],rc2_correct=base[i]["correct"]["RC2"])
    verify="--verify" in sys.argv
    with patch.object(v,"out",audit),patch.object(cv,"competition",competition),patch.object(cv,"filter_refs",filtering),patch.object(lm.api,"Chat",Meter),ThreadPoolExecutor(16) as pool,path.open("r" if verify else "a") as f:
        for r in pool.map(answer,[i for i in data if verify or i not in done]):
            if verify:assert r==done[r["id"]]
            else:print(json.dumps(r),file=f,flush=True)
    rows=read(path)
    assert len(rows)==len({r["id"] for r in rows})==30
    print(sum(r["correct"] for r in rows),sum(lm.refusal(r["answer"]) for r in rows))
    validate()
if __name__=="__main__":run()
