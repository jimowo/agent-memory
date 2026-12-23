from pathlib import Path
from hashlib import sha256
from collections import Counter
from qa_v3 import load
import json,re
dst=Path("v010/closerouter/rc_frozen")
raw=json.loads(Path("locomo10.json").read_bytes())
items=load()
docs={rank["conversation"]:d for rank,d,t in items}
from consistency_rc import signals,apply,re
out=dst.parent/"consistency"
out.mkdir(exist_ok=True)
for path,digest in json.loads((dst/"manifest.json").read_bytes()).items():
    assert sha256(Path(path).read_bytes()).hexdigest()==digest,path
data=list(map(json.loads,(dst/"baseline.jsonl").read_bytes().splitlines()))
caps={j:{x["dia_id"]:x["blip_caption"] for k,v in sample["conversation"].items() if re.fullmatch(r"session_\d+",k) for x in v if x.get("blip_caption")} for j,sample in enumerate(raw,1)}
labels={k:c for k,c,_ in (l.split(" ",2) for l in (dst/"labels.txt").read_text(encoding="utf-8-sig").splitlines()) if k.startswith("N") and c in ("E","S")}
assert Counter(labels.values())=={"E":17,"S":13}
def run(r):
    i=r["id"]
    c=items[int(i[1:])-1][0]['conversation'] if i[0]=='P' else int(i[1:].split('-')[0])
    hits=signals(r["question"],docs[c],r["refs"],caps[c],r["decision"])
    states={}
    for arm in ("","O","S","OS"):
        a=apply(r["decision"],hits,arm)
        states[arm or "RC"]=r["states"] if a==r["decision"] else {k:"R" for k in r["states"]}
    return dict(id=i,signals=hits,states=states)

if __name__=="__main__":
 import sys
 for r in data:
    if "--panel" in sys.argv and r["id"] not in labels:continue
    x=run(r)
    if x['signals']:print(r['id'],r["states"]["strict"],r["question"][:58],x["signals"])
