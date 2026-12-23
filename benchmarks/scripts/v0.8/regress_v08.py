"""Run paired full regression after validation. Use --execute for cache misses."""
import json,time
from concurrent.futures import ThreadPoolExecutor,as_completed
import full_qa as meter
import bench_qa10_v2 as api
from conditional_v08 import root,read,load,process,refusal,modes,chat
from validate_conditional import validate
from blind_v08 import rule
from reader import token_f1

def run(job):
    i,m=job
    row,docs,target=items[i-1]
    old=original[job]
    q=row["question"]
    assert old["refs"]==row[m][:5] and q==old["question"] and old["reference"]==target
    result=process(q,{k:docs[k] for k in old["refs"]},old["prediction"])
    p=result["prediction"]
    verdict=frozen.get((i,p))
    method="frozen"
    if verdict is None:
        method="rule"
        verdict=rule(dict(question=q,reference=target,prediction=p))
    if verdict is None:
        method="judge"
        verdict=int(chat(1,dict(question=q,reference=target,answer=p))[0])
    return dict(result,i=i,mode=m,question=q,reference=target,refs=old["refs"],
                baseline=old["prediction"],before=frozen[i,old["prediction"]],correct=verdict,
                method=method,f1=token_f1(p,target),pilot=i in pilot)

def write(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,indent=2),encoding="utf8")
    for i in range(10):
        try:
            tmp.replace(path)
            return
        except PermissionError:time.sleep(.1)
    path.write_bytes(tmp.read_bytes())

def save(errors):
    progress=dict(completed=len(rows),total=4599,legacy_budget_units=round(meter.spent,5),failures=len(errors))
    for m in modes:
        part=[r for r in rows.values() if r["mode"]==m]
        progress[m]=dict(n=len(part),baseline=sum(r["before"] for r in part),
                         correct=sum(r["correct"] for r in part),refusals=sum(refusal(r["prediction"]) for r in part))
    write(root/"progress.json",progress)
    write(root/"errors.json",errors)
    print(len(rows),progress["legacy_budget_units"],len(errors),flush=True)

if __name__=="__main__":
    if not validate():raise SystemExit("Validation failed")
    meter.ledger=root/"cost.txt"
    meter.spent=sum(map(float,meter.ledger.read_text().split())) if meter.ledger.exists() else 0
    api.Chat=meter.Budget
    items=load()
    original={(j["i"],j["mode"]):j for j in read("v07/answers.jsonl")}
    frozen={(j["i"],j["answer"]):j["final"] for j in read("v08/scores.jsonl")}
    pilot={j["i"] for j in json.loads((root/"pilot.json").read_bytes())}
    output=root/"regression.jsonl"
    rows={(j["i"],j["mode"]):j for j in read(output)} if output.exists() else {}
    jobs=[(i,m) for i in range(1,1534) for m in modes]
    for attempt in range(3):
        errors=[]
        with output.open("a",encoding="utf8") as f, ThreadPoolExecutor(8) as pool:
            futures={pool.submit(run,j):j for j in jobs if j not in rows}
            for future in as_completed(futures):
                j=futures[future]
                try:r=future.result()
                except Exception as e:
                    errors.append([*j,type(e).__name__,str(e)[:100]])
                    if "Budget limit" in str(e):
                        for pending in futures:pending.cancel()
                        break
                    continue
                rows[j]=r
                print(json.dumps(r),file=f,flush=True)
                if len(rows)%25==0: save(errors)
        save(errors)
        if not errors or meter.spent>=7.99:break
    if len(rows)!=4599:raise SystemExit("Incomplete regression")
