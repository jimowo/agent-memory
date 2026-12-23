from ablate_v08 import *
from collections import Counter

def report(rows,arm):
    counts=Counter()
    for r in rows:
        b,p=r["answers"]["baseline"],r["answers"][arm]
        old,new=r["grades"]["baseline"][0],r["grades"][arm][0]
        counts["ok"]+=new
        counts["refuse"]+=refusal(p)
        counts["gain"]+=new>old
        counts["loss"]+=new<old
        counts["new_error"]+=not new and not refusal(p) and (old or refusal(b))
        counts["wrong_from_refusal"]+=not new and not refusal(p) and refusal(b)
        counts["lost_to_refusal"]+=old and refusal(p)
        counts["changed_wrong"]+=not old and not new and not refusal(p) and not refusal(b) and clean(b)!=clean(p)
    return [counts[k] for k in ("ok","refuse","gain","loss","new_error","wrong_from_refusal","lost_to_refusal","changed_wrong")]

rows=json.loads((root/"results.json").read_bytes())
assert len(rows)==len({(j["i"],j["mode"]) for j in rows})==147
print("fallback",Counter(r["decision"] for r in rows if not re.fullmatch(r"\s*[1-5](?:\s*,\s*[1-5])*\s*",r["decision"])))
print("mean kept",sum(len(r["kept"]) for r in rows)/147)
for group in ["all","refusal","interference"]+modes:
    part=[r for r in rows if group in ("all",r["mode"],r["group"])]
    print(group,len(part),[report(part,a) for a in arms])
changes=[]
for r in rows:
    b=r["answers"]["baseline"]
    old=r["grades"]["baseline"][0]
    for arm in arms[1:]:
        p=r["answers"][arm]
        new=r["grades"][arm][0]
        if p==b:continue
        reason="修复" if new>old else "转拒答" if refusal(p) else "答对转误答" if old and not new else "拒答转误答" if not new and refusal(b) else "仍错" if not new else "仍对"
        changes.append([r["i"],r["mode"],arm,reason,r["question"],r["reference"],b,p])
        if arm=="both" and not new:print(*changes[-1])
def fmt(v):
    return str(v).replace("|","/").replace("\n"," ")
lines=["# 逐条变化","","仅列回答发生变化的组合。以冻结基线为对照。","","|题号|检索|实验|结果|问题|参考|原答|新答|","|---|---|---|---|---|---|---|---|"]
lines.extend("|"+"|".join(map(fmt,row))+"|" for row in changes)
(root/"changes.md").write_text("\n".join(lines),encoding="utf8")
