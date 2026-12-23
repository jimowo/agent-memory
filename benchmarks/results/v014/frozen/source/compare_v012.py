from rank_v012 import *
from lme_v012 import cv,competition,filtering,v,depth,guard
from selective_v012 import gate
import shutil
frozen=root/"candidates"
work=Path("comparison/v012")
def freeze():
    validate()
    files={}
    for p in [root/"manifest.json",root/"negative_inputs.json",Path("v011/hybrid_frozen/sha256.json")]:
        files[p.as_posix()]=sha(p)
        for k,d in json.loads(p.read_bytes()).items():
            assert sha(k)==d,k
            files[k]=d
    if not frozen.exists():
        for k in files:
            if k==lm.src.as_posix():continue
            dest=frozen/"snapshot"/k
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(k,dest)
        for a in ["AS","ARS"]:
            folder=frozen/a
            folder.mkdir()
            config=dict(version="v0.12-"+a,graph=50,dense=50,rrf_constant=60,candidates=50 if a=="ARS" else 30,protected_dense_graph=[14,6] if a=="ARS" else [0,0],depth=[10,15,20],guard="S",reader=lm.api.models[0],judge=lm.api.models[1],source="../snapshot")
            (folder/"config.json").write_text(json.dumps(config,indent=2))
            with (folder/"scores350.jsonl").open("w") as f:
                for r in read(root/"paired.jsonl"):print(json.dumps(dict(id=r["id"],category=r["category"],**r[a])),file=f)
        (frozen/"sha256.json").write_text(json.dumps({p.relative_to(frozen).as_posix():sha(p) for p in frozen.rglob("*") if p.is_file()},indent=2))
    for k,d in json.loads((frozen/"sha256.json").read_bytes()).items():assert sha(frozen/k)==d,k
    for k,d in files.items():
        if k!=lm.src.as_posix():assert sha(frozen/"snapshot"/k)==d
    print("frozen",len(files),flush=True)
def missing():
    old={r["id"] for r in read(root/"paired.jsonl")}
    data={x["question_id"]:x for x in json.loads(lm.src.read_bytes()) if x["question_id"] not in old}
    assert len(old)==350 and len(data)==150 and all(i[-4:]!="_abs" for i in data)
    graph={r["id"]:r["refs"] for r in read(lm.root/"graph.jsonl")}
    return data,graph
def run():
    freeze()
    work.mkdir(parents=True,exist_ok=True)
    with patch.object(h,"inputs",missing),patch.object(h,"out",work):
        h.build()
        extra()

def extra():
    data,graph=missing()
    old={r["id"]:r for r in read(work/"hybrid.jsonl")}
    assert old.keys()==data.keys()
    target=work/"extra.jsonl"
    done={r["id"]:r for r in read(target)}
    verify="--verify" in sys.argv
    def one(i):
        x=data[i]
        q=x["question"]+" [Question date: "+x["question_date"]+". I refers to user.]"
        d=lm.history(x)
        pool=protected(graph[i],old[i]["dense"])
        assert pool[:30]==old[i]["pool"]
        orders=[rank(x["question"],d,p) for p in (pool[:30],pool)]
        assert orders[0][:10]==old[i]["refs"]
        row=dict(id=i,category=x["question_type"],pool=pool)
        for a,order in zip(["AS","ARS"],orders):
            refs=order[:depth(x["question"])]
            preds,t=lm.infer(q,d,refs)
            p=preds[-1]
            guarded,why=guard(q,p,t,d,refs)
            r=dict(answer=p,trace=t,refs=refs,guarded=guarded,risks=why)
            review=gate(q,d,r)
            final="insufficient information" if review["block"] else p
            row[a]=dict(answer=final,correct=lm.grade(x,final,False),raw=r,review=review)
        return row
    with patch.object(v,"out",work),patch.object(cv,"competition",competition),patch.object(cv,"filter_refs",filtering),patch.object(lm.api,"Chat",v.Meter),ThreadPoolExecutor(36) as ex,target.open("r" if verify else "a") as f:
        jobs=[ex.submit(one,i) for i in data if verify or i not in done]
        for j in as_completed(jobs):
            r=j.result()
            if verify:assert done[r["id"]]==r
            else:
                print(json.dumps(r),file=f,flush=True)
                done[r["id"]]=r
                if len(done)%10==0:print(len(done),flush=True)
    assert done.keys()==data.keys()

if __name__=="__main__":run()
