from pathlib import Path
import json
from collections import Counter
from math import comb

root=Path("v09/p0")
data=[json.loads(s) for s in (root/"rows.jsonl").read_bytes().splitlines()]
assert [r["i"] for r in data]==list(range(1,1534))
lines=["# v0.9 P0 配对消融","",
"固定 v0.8 Rerank 完整路线的前五条及条件过滤结果。A 使用最长时间短语并按发言日换算，周、季节和模糊时长保留粒度。B 在问题有时间线索时按词项稀有度、同会话相邻两轮的相关性和时间线索，从整段对话补 8 条，要求模型返回新增来源和答案。C 复核被 X 拦截的非空候选，仅在模型指出原证据编号时恢复。合并时先恢复，再解析，解析命中优先于补检。题型只用于统计。","",
"同题同答案沿用 v0.8 冻结判分，其余使用 blind_v08.rule 和原模型裁判。MB 为已对齐的 Memobase 公开答案按本地流程计分，其原裁判为 272/320。F1 为词元重合，归一 F1 对规范化后相同的日期计满分。所有比率均为百分数。",""]
def state(x):
    return "对" if x["c"] else "拒" if x["r"] else "错"
changes=[]
for time,n in [(True,320),(False,1213)]:
    rows=[r for r in data if r["time"]==time]
    assert len(rows)==n
    lines.extend(["## "+("时间" if time else "非时间")+f"题（{n}）","",
    "|组|答对|准确率|Δ百分点|拒答率|F1|归一 F1|错→对|拒→对|对→错|拒→错|对→拒|错→拒|错→不同错|",
    "|---|"+"---:|"*13])
    base=sum(r["out"]["v08"]["c"] for r in rows)
    assert base==(204 if time else 722)
    for a in rows[0]["out"]:
        pairs=[(r["out"]["v08"],r["out"][a]) for r in rows]
        counts=Counter(state(x)+state(y) for x,y in pairs)
        c=sum(y["c"] for x,y in pairs)
        assert c-base==counts["错对"]+counts["拒对"]-counts["对错"]-counts["对拒"]
        vals=[a,c,f"{c*100/n:.2f}",f"{(c-base)*100/n:+.2f}"]
        vals.extend(f"{sum(y[k] for x,y in pairs)*100/n:.2f}" for k in "rfn")
        vals.extend(counts[k] for k in ["错对","拒对","对错","拒错","对拒","错拒"])
        vals.append(sum(state(x)==state(y)=="错" and x["p"]!=y["p"] for x,y in pairs))
        lines.append("|"+"|".join(map(str,vals))+"|")
        if a=="ABC":
            win=counts["错对"]+counts["拒对"]
            loss=counts["对错"]+counts["对拒"]
            m=win+loss
            p=min(1,2*sum(comb(m,k) for k in range(min(win,loss)+1))/2**m)
            summary=f"ABC 相对基线新增答对 {win}，损失 {loss}，双侧精确 McNemar p={p:.4g}（探索性）。"
            for r,(x,y) in zip(rows,pairs):
                if x["p"]!=y["p"]:
                    changes.append(dict(i=r["i"],time=time,transition=state(x)+"→"+state(y),q=r["q"],target=r["target"],before=x["p"],after=y["p"],changed=[k for k in "ABC" if r["out"][k]["p"]!=x["p"]]))
    lines.extend(["",summary,""])
    if time:
        for label,subset in [("原始前五",rows),("触发补检", [r for r in rows if "extra" in r["trace"]])]:
            hit=lambda r,extra:set(r["gold"])<=set(r["refs"]+extra)
            lines.append(f'{label} {len(subset)} 题，全部标注证据覆盖由 {sum(hit(r,[]) for r in subset)} 提高到 {sum(hit(r,r["trace"].get("extra",[])) for r in subset)}。覆盖只反映候选池。')
        lines.append("")
lines.extend(["[逐题结果](rows.jsonl) · [ABC 相对基线的答案变化](changes.jsonl) · [公开答案来源](https://github.com/memodb-io/memobase/blob/main/docs/experiments/locomo-benchmark/fixture/memobase/memobase_eval_0710_3000.json)","",
"在 memo-field 下运行 python -X utf8 run_p0.py 和 python -X utf8 report_p0.py。前者默认只读本地模型缓存，加 --execute 可请求缺失项。模型给出的来源只校验编号，仍可能误配。原评审题参与开发，非时间题也来自相同对话，不能视为独立测试。"])
(root/"changes.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in changes),encoding="utf8")
(root/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
print("\n".join(lines[6:]))
common=json.loads((root/"common.json").read_bytes())
assert [r["i"] for r in common]==[r["i"] for r in data if r["time"]]
with (root/"REPORT.md").open("a",encoding="utf8") as f:
    print("\n## 时间题统一重评\n",file=f)
    print("用 python -X utf8 rescore_p0.py 生成 [统一判分](common.json)，再运行 report_p0.py。统一重评不复用历史人工或盲审修正。回答与核验使用 Qwen3.5-35B-A3B，规则未决交给 DeepSeek-V3.2。\n",file=f)
    print("|组|答对|准确率|较统一基线 Δ 百分点|与 MB 都对|仅本组对|仅 MB 对|\n|---|---:|---:|---:|---:|---:|---:|",file=f)
    scores=[r["scores"] for r in common]
    b=sum(s["v08"] for s in scores)
    for a in scores[0]:
        c=sum(s[a] for s in scores)
        both=sum(s[a]*s["MB"] for s in scores)
        print(f'|{a}|{c}|{c/3.2:.2f}|{(c-b)/3.2:+.2f}|{both}|{c-both}|{sum(s["MB"] for s in scores)-both}|',file=f)
    print("\n本轮费用按缓存未命中请求的用量和项目单价估算约 %.3f 元。"%sum(map(float,(root/"cost.txt").read_text().split())),file=f)
    print("\n## 事后分析，仅 AC 拒答时采用补检\n",file=f)
    print("直接复用已评分候选，无新增模型请求。沿用冻结口径。这一策略是在查看结果后选择的，需独立验证。\n",file=f)
    for time in [True,False]:
        subset=[r["out"] for r in data if r["time"]==time]
        chosen=[o["ABC"] if o["AC"]["r"] else o["AC"] for o in subset]
        transitions=Counter(state(o["v08"])+state(y) for o,y in zip(subset,chosen))
        c=sum(y["c"] for y in chosen)
        print(f'- {len(subset)} 题中答对 {c}（{100*c/len(subset):.2f}%），拒答 {sum(y["r"] for y in chosen)}，正确转误答 {transitions["对错"]}，拒答转误答 {transitions["拒错"]}。',file=f)
    print("\n## 回归定位\n",file=f)
    print("ABC 的 11 道正确转误答中，9 道来自补检。例如第 375 题把 Coco 换成 Shadow，第 1060 题把 Colombia 换成 Brazil。另两道来自解析，第 413 题周末表达改写后失分，第 987 题选错日期。C 单独使用未覆盖正确答案，但从拒答释放的答案仍有 18 条误答。应优先核对补检事件和原答案的冲突，并强化释放答案前的来源校验。",file=f)
