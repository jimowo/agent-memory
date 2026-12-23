from mem0_v012 import *
from error_cases import marked
from collections import Counter
dest=Path("v013")
def index(p):return {r["id"]:r for r in read(p)}
def extract():
    assert "--execute" not in sys.argv
    freeze()
    for path,digest in json.loads((work/"manifest.json").read_bytes()).items():assert sha(path)==digest,path
    data={x["question_id"]:x for x in json.loads(lm.src.read_bytes())}
    ext=external(data)["gpt5"]
    old=index(root/"results.jsonl")
    checks=index(root/"selective/checks.jsonl")
    extra=index(work/"extra.jsonl")
    pairs=index(work/"paired500.jsonl")
    ranks=index(root/"ranks.jsonl")
    rows=sorted(read(work/"disagreements.jsonl"),key=lambda r:r["ars_correct"])
    assert len(rows)==60 and {r["id"] for r in rows}=={i for i,z in pairs.items() if z["score"]["ARS"]!=z["score"]["gpt5"]}
    with patch.object(cv,"competition",competition),patch.object(cv,"filter_refs",filtering):
        for n,row in enumerate(rows,1):
            i=row["id"]
            x=data[i]
            if i in old:
                r=old[i]["rows"]["AR"]
                s=checks[i]["checks"]["AR"]
                pool=ranks[i]["pool"]
            else:
                r=extra[i]["ARS"]["raw"]
                s=extra[i]["ARS"]["review"]
                pool=extra[i]["pool"]
            d=lm.history(x)
            q=x["question"]+" [Question date: "+x["question_date"]+". I refers to user.]"
            order=rank(x["question"],d,pool)
            refs=r["refs"]
            assert order[:depth(x["question"])]==refs
            ev={k:d[k] for k in refs}
            first=lm.answer(q,ev)
            state=lm.process(q,ev,first)
            pred,t=lm.infer(q,d,refs)
            assert pred[-1]==r["answer"] and t==r["trace"] and gate(q,d,r)==s
            assert row["ARS"]==("insufficient information" if s["block"] else pred[-1])
            for p,key in [(row["ARS"],"ars_correct"),(ext[i][0],"mem0_correct")]:
                assert lm.grade(x,p,i.endswith("_abs"))==row[key]
            marks=marked(x)
            row.update(n=n,date=x["question_date"],mem=ext[i][0],original=ext[i][1],refs=refs,first=first,state=state,trace=t,check=s,marks=marks,
              ranks={k:order.index(k)+1 if k in order else None for k in marks},docs={k:d[k] for k in dict.fromkeys(refs+marks+t["extra"])})
    dest.mkdir(exist_ok=True)
    (dest/"trace.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
    assert sum(r["ars_correct"] for r in rows)==25
if __name__=="__main__":extract()
