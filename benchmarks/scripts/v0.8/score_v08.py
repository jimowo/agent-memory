import json
from collections import Counter,defaultdict
from statistics import mean
from blind_v08 import load,root,rule,clean,modes,models
rows,selected,data=load()
audit={(r["i"],r["answer"]):r["votes"] for r in json.loads((root/"blind.json").read_bytes())}
assert set(audit)==set(data)
out=[]
for j in sorted(rows,key=lambda x:(x["i"],x["mode"])):
    i=j["i"]
    v=audit.get((i,j["prediction"]),{})
    result=rule(j)
    baseline=j["correct"] if result is None else result
    majority=next((b for b in (0,1) if list(v.values()).count(b)>=2),None)
    if result is not None:
        method="rule"
    elif not v:
        method="legacy"
    elif majority is not None:
        method="panel"
    else:
        method="unresolved"
    final=majority if method=="panel" else baseline
    out.append(dict(i=i,mode=j["mode"],old=j["correct"],normalized=baseline,final=final,
                    method=method,group=selected.get(i),votes=v,question=j["question"],
                    answer=j["prediction"],reference=j["reference"]))
assert len([r for r in out if r['votes']])==153
print("agreement",sum(v[models[0]]==v[models[1]] for v in audit.values()),len(audit))
print(Counter(r['method'] for r in out))
print("changed questions",len(set(r['i'] for r in out if r['votes'] and r['final']!=r['old'])))
for m in modes:
    a=[r for r in out if r["mode"]==m]
    assert len(a)==1533
    print(m,[sum(r[k] for r in a) for k in ("old","normalized","final")],Counter(r["final"]-r["old"] for r in a),sum(r["final"] for r in a if r["votes"]))
for k in ("old","normalized","final"):
    d={(r["i"],r["mode"]):r[k] for r in out}
    print(k,Counter(d[i,modes[2]]-d[i,modes[1]] for i in range(1,1534)))
for r in out:
    if r['method']=='unresolved':print("unresolved",r['i'],r['answer'][:70],r['votes'])
print("audit changes",Counter((r["group"],r["final"]-r["old"]) for r in out if r["votes"]))
same=defaultdict(set)
for r in out:same[r['i'],clean(r['answer'])].add(r['final'])
print("inconsistent",[(k[0],k[1][:35]) for k,v in same.items() if len(v)>1])
(root/"scores.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in out),encoding="utf8")
lines=["# 匿名复核明细","","票序为 GLM、DeepSeek、Qwen。2 表示存疑，未仲裁时省略第三票。","","|题号|方案|参考|回答|投票|原判|新判|依据|","|---:|---|---|---|---|---:|---:|---|"]
for r in out:
    if r["votes"] or r["old"]!=r["final"]:
        fields=[r["i"],r["mode"],r["reference"],r["answer"]," / ".join(map(str,r["votes"].values())),r["old"],r["final"],r["method"]]
        lines.append("|"+"|".join(str(s).replace("|","/").replace("\n"," ") for s in fields)+"|")
(root/"AUDIT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
