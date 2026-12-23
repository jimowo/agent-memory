from ablate_v08 import *
from collections import Counter

rows=json.loads((root/"panel.json").read_bytes())
for r in rows:
    for a in arms:
        if r["panel"][a][0] is None:print("ambiguous",r["i"],a,r["answers"][a][:65])
assert len(rows)==147
lines=["# 拒答复查与事件过滤消融","",
       "49 道定向回归题，三种检索各 49 条。每题各方案固定同一份原始前五条证据。总计 147 个配对样本，跨检索存在重复问题。","",
       "复查只在明确拒答后触发一次，要求从原文提取最短充分答案，仍允许拒答。过滤由相同的 Qwen3.5-35B-A3B 选择与人物、动作、对象、意图和时间匹配的发言，保留原排序。未选中时回退到原证据。组合先过滤再回答，若拒答则基于过滤后的证据复查。","",
       "新增误答指原本答对或拒答，后来给出判错的实质回答。原本答错变为另一错误单列。退步包括原本答对变为误答或拒答，两列有重叠。"]
for method,title in [("grades","冻结 v0.8 对照"),("panel","统一盲审复核")]:
    lines+=["","## "+title,"","|子集|方案|答对|准确率|拒答|改善|退步|新增误答|其中拒答转错|错换错|","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for subset in ["all","refusal","interference"]+modes:
        part=[r for r in rows if subset in ("all",r["mode"],r["group"])]
        for a in arms:
            c=Counter()
            for r in part:
                b,p=r["answers"]["baseline"],r["answers"][a]
                old,new=[r[method][k][0] for k in ("baseline",a)]
                if old is None:old=r["grades"]["baseline"][0]
                if new is None:new=r["grades"][a][0]
                c["ok"]+=new
                c["refuse"]+=refusal(p)
                c["gain"]+=new>old
                c["loss"]+=new<old
                c["new"]+=not new and not refusal(p) and (old or refusal(b))
                c["wrong"]+=not new and not refusal(p) and refusal(b)
                c["changed"]+=not old and not new and not refusal(p) and not refusal(b) and clean(b)!=clean(p)
            fields=[subset,a,f"{c['ok']}/{len(part)}",f"{c['ok']/len(part):.2%}"]+[c[k] for k in ("refuse","gain","loss","new","wrong","changed")]
            lines.append("|"+"|".join(map(str,fields))+"|")
lines+=["","## 统一盲审下的新增误答","","|题号|检索|方案|原答|新答|参考|","|---:|---|---|---|---|---|"]
for r in rows:
    for a in arms[1:]:
        b,p=r["answers"]["baseline"],r["answers"][a]
        if (r["panel"]["baseline"][0] or refusal(b)) and not refusal(p) and r["panel"][a][0]==0:
            lines.append("|"+"|".join(str(x).replace("|","/").replace("\n"," ") for x in [r["i"],r["mode"],a,b,p,r["reference"]])+"|")
(root/"tables.md").write_text("\n".join(lines)+"\n",encoding="utf8")
