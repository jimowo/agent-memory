"""Run from memo-field with --execute. Only rankings and input text are reused."""
import json,sys,time,random,threading,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from collections import Counter
import bench_qa10_v2 as api
from qa_v3 import load
from blind_v08 import rule
from conditional_v08 import process,answer,refusal
from temporal_v09 import resolve
from reader_v010 import check
from closerouter import Chat,QA,JUDGE

root=Path("v010/closerouter")
root.mkdir(exist_ok=True)
arms=["v09","all","B","AB"]
lock=threading.Lock()
assert api.models==[QA,JUDGE]
class RunChat(Chat):
    def __init__(self,path,cap,folder):
        super().__init__(path,cap,root)
    def settle(self,bound,r):
        u=r.get("usage",{})
        with lock,(root/"usage.jsonl").open("a") as f:
            print(json.dumps([r.get("model"),u.get("prompt_tokens"),u.get("completion_tokens")]),file=f)
    def post(self,path,data):
        if data['model']==QA:data=dict(data,reasoning_effort='low',max_tokens=4096)
        for n in range(3):
            r=super().post(path,data)
            v=r["choices"][0]
            s=(v["message"].get("content") or "").strip()
            judge=data["model"]==JUDGE
            if v["finish_reason"]=="stop" and s and (not judge or s in ("0","1")):
                return r
            if not judge and data["max_tokens"]==120 and v["finish_reason"]=="length" and s:return r
            data=dict(data,max_tokens=(32 if judge else 6144)*(n+1))
            if judge:
                data["messages"]=[*data["messages"],dict(role="user",content="Return a single digit, 0 or 1. No explanation." )]
        raise ValueError("invalid output")
api.Chat=RunChat

def inputs():
    items=load()
    docs={r["conversation"]:d for r,d,_ in items}
    a=[(f"P{i}",r["question"],d,r["Rerank"][:5],t,int(r["category"])==2)
       for i,(r,d,t) in enumerate(items,1)]
    for r in json.loads(Path("v010/inputs.json").read_bytes()):
        d=docs[r["conversation"]]
        assert all(d[k]==v for k,v in r["ev"].items())
        a.append((r["id"],r["question"],d,list(r["ev"]),None,False))
    assert len(a)==len(set(x[0] for x in a))==1979 and sum(x[-1] for x in a)==320
    random.Random(1010).shuffle(a)
    return a

def evaluate(job):
    i,q,d,refs,target,temporal=job
    ev={k:d[k] for k in refs}
    first=answer(q,ev)
    state=dict(baseline=first,**process(q,ev,first))
    p,t=resolve(q,d,refs,state)
    verified,_=check(q,d,refs,t,"")
    baseline=verified if refusal(state["prediction"]) else p
    b,notes=check(q,d,refs,t,"B")
    ab,_=check(q,d,refs,t,"AB")
    out=dict(v09=baseline,all=verified,B=b,AB=ab)
    grade=0
    method="negative" if i.startswith("N") else "refusal"
    if i.startswith("P") and not refusal(p):
        grade=rule(dict(question=q,reference=target,prediction=p))
        method="rule"
        if grade is None:
            grade=int(api.chat(1,dict(question=q,reference=target,answer=p))[0])
            method="model"
    assert all(refusal(v) or v==p for v in out.values())
    return dict(id=i,question=q,refs=refs,time=temporal,target=target,first=first,state=state,
                trace=t,notes=notes,answers=out,grade=grade,method=method,
                scores={a:"R" if refusal(v) else "C" if grade else "W" for a,v in out.items()})

def write(name,text):
    tmp=root/(name+f".{os.getpid()}.tmp")
    for delay in (0,.05,.2,.5,1):
        time.sleep(delay)
        try:
            tmp.write_text(text,encoding="utf8")
            tmp.replace(root/name)
            return
        except PermissionError:
            continue
    print("Progress file busy, retaining durable rows",flush=True)

def report(rows,status):
    sets={"positive":[r for r in rows if r["id"][0]=="P"],"negative":[r for r in rows if r["id"][0]=="N"]}
    sets.update(time=[r for r in sets["positive"] if r["time"]],other=[r for r in sets["positive"] if not r["time"]])
    info=dict(status=status,models=api.models,completed=len(rows),total=1979,updated=time.strftime("%Y-%m-%d %H:%M:%S"))
    for k,rs in sets.items():
        info[k]={"n":len(rs)}
        for a in arms:
            info[k][a]=dict(Counter(r["scores"][a] for r in rs))
    info["pid"]=os.getpid()
    write("progress.json",json.dumps(info,indent=2))
    print(info["updated"],status,len(rows),len(sets["positive"]),len(sets["negative"]),flush=True)
    if status=="complete":
        from report_cr import finish
        finish(sets,root,arms)

def main():
    cases=inputs()
    if "--pilot" in sys.argv:cases=cases[:8]
    f=root/"rows.jsonl"
    done={r["id"]:r for r in map(json.loads,f.read_bytes().splitlines())} if f.exists() else {}
    report(list(done.values()),"running")
    for attempt in range(4):
        pending=[j for j in cases if j[0] not in done]
        if not pending:break
        errors=0
        with ThreadPoolExecutor(int(os.getenv("CR_WORKERS","24"))) as pool,f.open("a",encoding="utf8") as dest:
            jobs={pool.submit(evaluate,j):j[0] for j in pending}
            for fut in as_completed(jobs):
                try:r=fut.result()
                except Exception as e:
                    errors+=1
                    print(jobs[fut],type(e).__name__,str(e)[:70],flush=True)
                    if errors>=60 or any(str(e).endswith(str(k)) for k in (401,402,403)):
                        for j in jobs:j.cancel()
                        report(list(done.values()),"paused")
                        return
                    continue
                print(json.dumps(r),file=dest,flush=True)
                done[r["id"]]=r
                if len(done)%10==0:report(list(done.values()),"running")
        if not errors or not done or "--execute" not in sys.argv:break
        time.sleep(5)
    report(list(done.values()),"complete" if len(done)==1979 else "pilot" if "--pilot" in sys.argv else "incomplete")

if __name__=="__main__":main()

