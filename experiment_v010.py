from bench_v010 import root,batch,read,docs,refusal,neg
from gated_v09 import items
from reader_v010 import check,arms
import sys

def panel():
    pos=[]
    for x in read("v09/gated/positive_independent.jsonl"):
        b,a,p=x["answers"]
        if refusal(b) and not refusal(a):
            i=x["i"]
            pos.append(dict(id=f"P{i}",question=x["question"],conversation=items[i-1][0]["conversation"],
                refs=x["refs"],t=x["trace"],initial=b,pred=p,correct=x["correct"][1]))
    assert len(pos)==47 and sum(x["correct"] for x in pos)==25
    return pos

def run(x):
    d=docs[x["conversation"]]
    results={}
    notes=None
    for arm in arms:
        p,n=check(x["question"],d,x["refs"],x["t"],arm)
        notes=n or notes
        results[arm or "all"]=p
    if refusal(x["initial"]):assert results["all"]==x["pred"]
    return dict(id=x["id"],question=x["question"],candidate=x["t"]["candidate"],v09=x["pred"],out=results,notes=notes)

if __name__=="__main__":
    if "--neg" in sys.argv:
        sample=list(read(root/"baseline.jsonl"))
        assert len(sample)==446
        batch(sample,run,"negative")
    else:batch(panel(),run,"positive")
