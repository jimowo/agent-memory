from pairs_data import pairs,docs
from pathlib import Path
from collections import Counter
import json
groups = {
 ("检索","缺少关键发言或多跳事实"): [3,65,77,126,177,211,234,239,246,253,261,272,392,402,416,556,629,641,678,736,755,756,759,778,871,877,915,942,978,1008,1033,1066,1077,1094,1126,1191,1194,1248,1265,1420,1434,1441],
 ("检索","标注之外的替代证据或补充事实"): [42,46,105,434,891,1110,1283,1516],
 ("上下文干扰","选择了另一组没有的时间短语来源"): [18,73,1070,1232,1246],
 ("上下文干扰","新增发言中可追溯的竞争答案或多余细节"): [224,315,521,692,1049,1471],
 ("回答模型","已有相关证据仍拒答，可能受上下文影响"): [19,103,118,156,201,229,297,305,365,371,381,488,670,683,708,727,818,844,884,890,951,962,963,991,1006,1074,1123,1143,1161,1167,1199,1216,1392,1463,1487,1510,1511,1531],
 ("回答模型","时间选择、事实遗漏、计数或答非所问"): [123,134,403,565,973,979,987,1135,1359],
 ("疑似裁判误判","语义等价或兼容信息被区别评分"): [124,141,148,313,498,613,808,974,1018,1343],
 ("疑似裁判误判","明显漏项或过宽判对，含粒度不一致"): [175,279,450,596,608,643,1231,1326],
 ("待定","标注与原文范围、精度或主体存在歧义"): [99,255,288,459,530,550,558,644,699,714,1022,1170,1178,1214,1217,1305,1307,1351,1512],
 ("待定","替代证据、指代、猜测或多重因素难区分"): [28,31,155,437,473,538,710,806,903,930,936,1031,1314,1353]
}
labels={i:k for k,v in groups.items() for i in v}
print(set(pairs)-set(labels),set(labels)-set(pairs))
assert set(labels)==set(pairs) and sum(map(len,groups.values()))==len(pairs)==159
out=[]
for i,(w,l) in pairs.items():
    cat,note=labels[i]
    doc=docs[w["conversation"]-1]
    added=[k for k in l["refs"] if k not in w["refs"]]
    lost=[k for k in w["refs"] if k not in l["refs"]]
    if note.startswith("选择"):assert l["time"]["ref"] in added
    out.append(dict(i=i,category=cat,reason=note,win=w,loss=l,only_loss=added,only_win=lost,
                    evidence={k:doc[k] for k in dict.fromkeys(w["refs"]+l["refs"]+w["gold"])}))
print(Counter((r["category"],r["win"]["mode"]) for r in out))
print(Counter((r["reason"],r["win"]["mode"]) for r in out))
Path("v08/review.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in out),encoding="utf8")
from collections import defaultdict
summary=defaultdict(Counter)
lines=["# v0.8 翻转题逐题复核","","方向指加入向量融合后原裁判分数的变化。候选归因未改动分数。题号对应全量结果的 i。","","|题号|方向|归因|问题|参考|原判通过|原判未通过|依据|","|---:|---|---|---|---|---|---|---|"]
for j in out:
    w,l=j["win"],j["loss"]
    direction="改善" if w["mode"]=="Rerank" else "退步"
    summary[j["category"]][direction]+=1
    fields=[j["i"],direction,j["category"],w["question"],w["reference"],w["prediction"],l["prediction"],j["reason"]]
    lines.append("|"+"|".join(str(s).replace("|","/").replace("\n"," ") for s in fields)+"|")
Path("v08/CASES.md").write_text("\n".join(lines)+"\n",encoding="utf8")
