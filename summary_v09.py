from pathlib import Path
from collections import Counter
import json
root=Path("v09")
def read(name):return list(map(json.loads,(root/name).read_bytes().splitlines()))
def grades(name):
    return {(r["i"],r["answer"]):r["votes"] for r in json.loads((root/name).read_bytes())}

def consensus(v):
    return next((n for n in [1,0] if v.count(n)>=2),None)

def resolve(x,new,old):
    j=x["record"]
    x["new_votes"]=new[j["i"],j["prediction"]]
    x["old_votes"]=old.get((j["i"],j["baseline"]),[])
    if consensus(x["new_votes"])==1:return "J"
    if consensus(x["old_votes"])==0:return "B"
    if consensus(x["new_votes"]) is None:return "U"
    votes=Counter(v["label"] for v in x["votes"].values())
    for label in "FEHIR":
        if votes[label]>=2:return label
    return "U"

if __name__=="__main__":
    rows=read("votes.jsonl")
    print(len(rows),Counter("".join(v["label"] for v in x["votes"].values()) for x in rows).most_common(20))
    print(Counter((x["votes"]["0"]["label"],x["votes"]["1"]["label"]) for x in rows))
    if (root/"new_check.json").exists():
        new,old=grades("new_check.json"),grades("old_check.json")
        for x in rows:x["label"]=resolve(x,new,old)
        print(Counter((x["record"]["transition"],x["label"]) for x in rows))
        print(Counter(''.join(v['label'] for v in x['votes'].values()) for x in rows if x['label']=='U').most_common(15))
