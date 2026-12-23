from ablate_v08 import *
import blind_v08 as blind
rows=json.loads((root/"results.json").read_bytes())
old={(j["i"],j["mode"]):j for j in read("v07/answers.jsonl")}
docs=[{t["dia_id"]:[c[s+"_date_time"],t["speaker"],t["text"]] for s,v in c.items() if s+"_date_time" in c for t in v} for c in [x["conversation"] for x in json.loads(Path("locomo10.json").read_bytes())]]
blind.data={}
for r in rows:
    j=old[r["i"],r["mode"]]
    for p in r["answers"].values():
        if rule(dict(j,prediction=p)) is None:
            blind.data[r["i"],p]=dict(question=j["question"],reference=j["reference"],source=[docs[j["conversation"]-1][k] for k in sorted(j["gold"])],answer=p)
ms=blind.models
with ThreadPoolExecutor(8) as pool:
    votes=dict(pool.map(blind.vote,[(m,k) for k in blind.data for m in ms[:2]]))
    extra=[(ms[2],k) for k in blind.data if votes[ms[0],k]!=votes[ms[1],k] or votes[ms[0],k]==2]
    print(len(blind.data),len(extra),flush=True)
    votes.update(pool.map(blind.vote,extra))
for r in rows:
    r["panel"]={}
    for a,p in r["answers"].items():
        k=r["i"],p
        v=[votes[m,k] for m in ms if (m,k) in votes]
        g=rule(dict(question=r["question"],prediction=p,reference=r["reference"]))
        if v:
            g=next((b for b in [0,1] if v.count(b)>=2),None)
        r["panel"][a]=[g,v]
(root/"panel.json").write_text(json.dumps(rows,indent=2),encoding="utf8")
