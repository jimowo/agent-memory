from experiment_v010 import panel,root,read,neg,refusal,arms
import json
from math import comb

def index(name):
    rows=list(read(root/(name+".jsonl")))
    d={r["id"]:r for r in rows}
    assert len(d)==len(rows)
    return d

labels={x["id"]:x["correct"] for x in panel()}
pos,negative,base=map(index,("positive","negative","baseline"))
assert set(labels)==set(pos) and set(negative)==set(base) and len(base)==446
pilot={k for k,x in base.items() if any(x["conversation"]==y["conversation"] and x["question"]==y["question"] for y in neg)}
assert len(pilot)==50
for y,r in zip(neg,read("v09/gated/negative_independent.jsonl")):
    assert [x["pred"] for x in base.values() if x["conversation"]==y["conversation"] and x["question"]==y["question"]]==[r["answers"][2]]
allrows=pos|negative
def released(a):
    return {i for i,x in allrows.items() if not refusal(x["v09"] if a=="v09" else x["out"][a])}
good={k for k in labels if labels[k]}
bad=set(labels)-good
N=set(negative)
v=released("v09")
assert (len(v&good),len(v&bad),len(v&N))==(18,8,81)
lines=["# v0.10 证据阅读与核验消融","",
"正样本来自 v0.9 独立核验前由拒答恢复的 25 个正确候选与 22 个错误候选，沿用冻结判分。负样本为 LoCoMo 全部 446 道 category 5，所有实质回答均计误答。旧 50 题逐题复现，另列其余 396 题。两类样本分别沿用 Rerank 和 Graph 的前五条，禁止跨集汇总准确率。","",
"v09 只独立核验从拒答恢复的候选。all 将同一核验扩展至所有非空候选。A 按发言人分组，B 用 Qwen3.5-35B-A3B 从同一批原文逐条提取事实笔记，C 要求核对发言者、行动者、对象、事件阶段与日期。八种组合均用 DeepSeek-V3.2 判定放行或拒答。B 笔记跨组共享，保留原文，未使用参考答案。无候选直接拒答，所有组均不改写答案。","",
"|策略|保留正确/25|救回/丢失正确|放行误答/22|拦回/新增误答|旧负/50|其余负/396|全部负/446|负误答率|负拦回/新增|",
"|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
groups=["v09","all",*arms[1:]]
for a in groups:
    s=released(a)
    lines.append(f"|{a}|{len(s&good)}|{len((s-v)&good)}/{len((v-s)&good)}|{len(s&bad)}|{len((v-s)&bad)}/{len((s-v)&bad)}|{len(s&pilot)}|{len((s&N)-pilot)}|{len(s&N)}|{len(s&N)/446:.2%}|{len((v-s)&N)}/{len((s-v)&N)}|")
lines+=["","变化均与 v09 配对。比较 A/B/C 的独立收益应使用 all 对照。小样本经过错误筛选，不能据此推算 1533 题准确率。其余 396 题也来自相同对话。","",
"## 逐题放行记录","",
"1 表示放行，0 表示拒答。","",
"|编号|候选原判|"+"|".join(groups)+"|候选|","|---|"+"---|"*(len(groups)+2)]
for k in sorted(labels,key=lambda x:int(x[1:])):
    lines.append("|"+k+"|"+("对" if labels[k] else "错")+"|"+"|".join(str(int(k in released(a))) for a in groups)+"|"+pos[k]["candidate"].replace("|","／").replace("\n"," ")+"|")
usage=json.loads((root/"usage.json").read_bytes())
lines+=["","## 复现与用量","","在 memo-field 下依次运行 python bench_v010.py、python experiment_v010.py、python experiment_v010.py --neg、python report_v010.py。默认使用断点与缓存，缺失的模型调用需 --execute。费用按本轮时间窗内新增的本地模型缓存用量和项目单价估算，含格式重试约 %.3f 元，非账单。"%sum(x["yuan"] for x in usage.values()),"",
"[正样本](positive.jsonl) · [负样本](negative.jsonl) · [基线](baseline.jsonl) · [用量](usage.json)"]
(root/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
print("\n".join(lines[6:17]))
with (root/"REPORT.md").open("a",encoding="utf8") as f:
    print("\n## 归因与限制\n",file=f)
    print("负样本中 336 题无实质候选，51 题拒答后恢复，59 题原先直接作答。all 在最后一类新增核验，拦下 44 条。AB 再比 all 净少 3 条，配对结果为拦回 11 条、新增 8 条。现有 47 题均是拒答后恢复，无法估算扩大核验对普通正确答案的影响。ABC 未达到保留正确数的目标。旧负样本中 Andrew 与 Audrey 的护理观点错配在 AB 下仍未解决。\n",file=f)
    for a in ("B","AB","ABC"):
        s=released(a)
        print(f"- {a} 拦回误答 {sorted((v-s)&bad)}，新增误答 {sorted((s-v)&bad)}，丢失正确 {sorted((v-s)&good)}，救回正确 {sorted((s-v)&good)}。",file=f)
    print("\n费用以 usage.json 为准。并发写入的首次预留日志 cost.txt 有损坏，未用于汇总。模型输出格式异常时用单数字指令重试。",file=f)
