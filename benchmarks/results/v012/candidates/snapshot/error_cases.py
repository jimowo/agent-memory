from freeze_hybrid import *
from lme_coverage import coverage
def marked(x):
    keys=[]
    for j,s in enumerate(x['haystack_sessions']):
        n=0
        for t in s:
            if t.get('has_answer') is True:keys.append(f"D{j}:{n}")
            n+=(len(t["role"]+": "+t["content"])+14999)//15000
    return keys
def cases():
    data,g=inputs()
    ranks={r["id"]:r for r in read(out/'hybrid.jsonl')}
    with patch.object(cv,"competition",competition),patch.object(cv,"filter_refs",filtering):
        for r in read(out/"answers_hybrid.jsonl"):
            if r["correct"]:continue
            i=r["id"]
            x=data[i]
            d=lm.history(x)
            q=x["question"]+" [Question date: "+x["question_date"]+". I refers to user.]"
            ev={k:d[k] for k in r['refs']}
            first=lm.answer(q,ev)
            state=lm.process(q,ev,first)
            assert state["kept"]==r["trace"]["kept"]
            yield i,x,d,marked(x),r,first,state,ranks[i],g[i]
if __name__=="__main__":
 for i,x,d,g,r,f,s,h,a in cases():
    if not set(g)<=set(r["refs"]):continue
    print(i,x["question_date"],"first",f[:75],"post",s["prediction"][:75],s["fallback"],s["retried"])
    for k in g:print("+" if k in s["kept"] else "-",k,d[k]["date"],d[k]["text"][:410])
