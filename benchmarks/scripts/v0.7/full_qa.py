"""Run after the paired ten-question gate. Results are resumable per answer."""
import json
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from statistics import mean
import qa_v3 as qa
import bench_qa10_v2 as api

folder = Path("v07")
folder.mkdir(exist_ok=True)
ledger = folder/"cost.txt"
lock = threading.Lock()
spent = sum(map(float,ledger.read_text().split())) if ledger.exists() else 0


class Budget(api.Chat):
    def reserve(self,data):
        global spent
        rate = api.legacy_budget_weights[api.models.index(data["model"])]
        amount = ((len(json.dumps(data).encode())+128)*rate[0]+data["max_tokens"]*rate[1])/1e6
        with lock:
            if spent+amount>8:
                raise RuntimeError("Budget limit")
            spent += amount
            with ledger.open("a") as f:
                print(amount,file=f)
        return amount,rate

    def settle(self,bound,result):
        global spent
        amount,rate = bound
        u = result.get("usage",{})
        if "prompt_tokens" in u and "completion_tokens" in u:
            delta = (u["prompt_tokens"]*rate[0]+u["completion_tokens"]*rate[1])/1e6-amount
            with lock:
                spent += delta
                with ledger.open("a") as f:
                    print(delta,file=f)


def gate():
    old = json.loads(Path("qa10_v2.json").read_bytes())["results"]
    new = json.loads(Path("qa10_v3.json").read_bytes())
    assert len(new)==30
    for a,b in zip(old,new,strict=True):
        assert all(a[k]==b[k] for k in ("i","refs","mode","reference","question"))
        assert b["correct"]>=a["correct"]
        if b["i"] in (9,10):
            assert b["time"]["precision"]=="week" and b["correct"]
        if b["i"]==6:
            assert b["prediction"]=="2023-05-20" and not b["correct"]


def conflict(j):
    t = j["time"]
    if not t or j["correct"] or j["method"]!="date" or t["ref"] not in j["gold"]:
        return None
    ref = qa.normalize(j["reference"])
    pred = qa.normalize(j["prediction"])
    if ref is None or pred is None or type(ref)!=type(pred):
        return None
    if isinstance(ref,tuple) and ref[0]!=pred[0]:
        return None
    doc = qa.items[j["i"]-1][1][t["ref"]]
    return dict(j,source=doc,status="confirmed" if j["i"]==6 and t["ref"]=="D2:1" else "review")


def save(rows):
    for name,values in (("answers",rows.values()),("conflicts",filter(None,map(conflict,rows.values())))):
        path = folder/(name+".jsonl")
        tmp = path.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(j)+"\n" for j in values),encoding="utf8")
        for retry in range(10):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                import time
                time.sleep(0.2)
        else:
            path.write_bytes(tmp.read_bytes())
    summary = dict(completed=len(rows),total=4599,legacy_budget_units=round(spent,5))
    for m in qa.modes:
        group = [j for j in rows.values() if j["mode"]==m]
        if group:
            summary[m] = dict(n=len(group),accuracy=mean(j["correct"] for j in group),f1=mean(j["f1"] for j in group))
    (folder/"progress.json").write_text(json.dumps(summary,indent=2))
    print(len(rows),round(spent,5),flush=True)


if __name__=="__main__":
    gate()
    api.Chat = Budget
    qa.items = qa.load()
    path = folder/"answers.jsonl"
    rows = {}
    if path.exists():
        for line in path.read_text().splitlines():
            j = json.loads(line)
            rows[j["i"]-1,j["mode"]] = j
    jobs = [(i,m) for i in range(len(qa.items)) for m in qa.modes]
    for job in jobs[:30]:
        rows[job] = qa.run(job)
    save(rows)
    for attempt in range(3):
        errors = []
        with ThreadPoolExecutor(10) as pool:
            futures = {pool.submit(qa.run,k):k for k in jobs if k not in rows}
            for f in as_completed(futures):
                k = futures[f]
                try:
                    rows[k] = f.result()
                except Exception as exc:
                    errors.append([*k,type(exc).__name__,str(exc)[:100]])
                    continue
                if len(rows)%50==0:
                    try:
                        save(rows)
                    except OSError as err:
                        print(err,flush=True)
        save(rows)
        (folder/"errors.json").write_text(json.dumps(errors))
        if not errors or spent>=7.99:
            break
    if errors:
        raise SystemExit("Incomplete: see v07/errors.json")

