"""Apply the same grader to all time answers, including previously frozen grades."""
from run_p0 import root,chat,rule,json,ThreadPoolExecutor
from pathlib import Path

def rescore(r):
    seen={}
    out={}
    for a,v in r["out"].items():
        p=v["p"]
        if p not in seen:
            s=rule(dict(question=r["q"],reference=r["target"],prediction=p))
            if s is None:
                s=int(chat(1,dict(question=r["q"],reference=r["target"],answer=p))[0])
            seen[p]=s
        out[a]=seen[p]
    return dict(i=r["i"],scores=out)

if __name__=="__main__":
    rows=[r for r in map(json.loads,(root/"rows.jsonl").read_bytes().splitlines()) if r["time"]]
    assert len(rows)==320
    with ThreadPoolExecutor(8) as pool:
        data=list(pool.map(rescore,rows))
    (root/"common.json").write_text(json.dumps(data,indent=2),encoding="utf8")
    print({a:sum(r["scores"][a] for r in data) for a in data[0]["scores"]})
