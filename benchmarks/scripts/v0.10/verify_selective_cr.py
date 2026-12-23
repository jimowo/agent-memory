from run_selective_cr import byid,inputs,ThreadPoolExecutor,out,json
from regression_cr import evaluate
from selective_cr import respond

def verify(j):
    r=evaluate(j)
    i,q,d,refs,_,_=j
    original=byid[i]
    for key in ("answers","scores","trace","notes","grade"):
        assert r[key]==original[key],(i,key)
    if i in saved:assert respond(q,d,refs)==saved[i],i
if __name__=="__main__":
    saved={r["id"]:r["decision"] for r in map(json.loads,(out/"decisions.jsonl").read_bytes().splitlines())}
    with ThreadPoolExecutor(16) as pool:list(pool.map(verify,inputs()))
    print("Baseline and B matched 1979, live route matched",len(saved))
