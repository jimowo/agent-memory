from review_cr import cases,rows,root,Counter,re,json
labels={}
for line in (root/"review_labels.txt").read_text(encoding="utf-8-sig").splitlines():
    k,c,why=line.split(" ",2)
    assert k not in labels
    labels[k]=(c[0],c.endswith("!"),why)
assert set(labels)==set(cases) and len(labels)==132 and len(rows)==len(set(x["id"] for x in rows))==1979
names=dict(T="时间粒度与锚点",S="主体归属",E="事件错配",I="证据不足",L="负标签待核")
def flag(r):return r["state"]["flag"]
def contrast(q,p):
    return any(re.search(r"\b"+re.escape(n)+r"\b",q) for n in re.findall(r"\bnot\s+([A-Z][a-z]+)\b",p))
def route(r,mode):
    if mode in ("B","v09"):return r["scores"][mode]
    if flag(r)!="X":return r["scores"]["v09"]
    if "date" in mode and r["question"].lower().startswith("when "):return r["scores"]["v09"]
    if "actor" in mode and contrast(r["question"],r["trace"]["candidate"]):return "R"
    return r["scores"]["B"]
lines=["# B 组 132 题复核与选择性核验回放","",
"正例为 v0.9 判对、B 拒答的 67 题，负例为 category 5 中 B 未拒答的 65 题。按可见原文、事实笔记、参考或标注线索人工归一个主要矛盾。二元裁判没有解释，归类是诊断推断。按原分统计，未声称所有拒答都不合理或所有放行都是幻觉。N 表示未发现竞争，C 表示竞争事件，X 表示前提存疑。","",
"T 包含粒度、日期换算、截止点和时间锚点。S 包含错误主体及对错误主体的明确纠正。E 包含行为、对象、阶段或场次错配。I 包含缺失证据、过度推断、信息不全。L 为原文支持或可合理推得的负样本。纠正前提为额外标记，不重复计入主因。",""]
for prefix,n,title in [('P',67,'正确转拒答'),('N',65,'负样本放行')]:
    lines.extend(["## "+title,"","|标志|数量|"+"|".join(names.values())+"|明确纠正前提|","|---|---:|---:|---:|---:|---:|---:|---:|"])
    for f in ["N","C","X","合计"]:
        ks=[k for k,x in cases.items() if k.startswith(prefix) and f in (flag(x['r']),"合计")]
        m=len(ks)
        if f=="合计":assert m==n
        cnt=Counter(labels[k][0] for k in ks)
        def cell(v):return f"{v} ({v/m:.1%})" if m else "—"
        lines.append("|"+"|".join([f,str(m)]+[cell(cnt[c]) for c in names]+[cell(sum(labels[k][1] for k in ks)) if prefix=="N" else "—"])+"|")
    lines.append("")
lines+=["## 全量触发代价","","|标志|可答题|负样本|拦下正确|拦下可答题误答|拦下负样本误答|仍放行负样本|","|---|---:|---:|---:|---:|---:|---:|"]
for f in "NCX":
    rs=[r for r in rows if flag(r)==f]
    a=Counter((r["id"][0],r["scores"]["v09"],r["scores"]["B"]) for r in rs)
    p=sum(x["id"][0]=="P" for x in rs)
    lines.append(f"|{f}|{p}|{len(rs)-p}|{a['P','C','R']}|{a['P','W','R']}|{a['N','W','R']}|{a['N','W','W']}|")
lines+=["","## 离线策略对比","","候选策略只读原标志、问题及候选，不使用标签或题号。X 以外保留 v0.9。日期分流仅对 When 开头的问题保留 v0.9。人物纠偏指候选有 not + 首字母大写的名字且名字在题中，模拟把此类回答单独返回前提冲突，并在严格二元评测中按拒答计。此规则仅适合诊断，可能误伤否定、比较和多主体问题。","","|策略|正确|准确率|拒答率|可答题误答|负误答|负误答率|","|---|---:|---:|---:|---:|---:|---:|"]
out=[]
for mode,label in [('v09','v0.9'),('B','全量 B'),('X','仅 X'),('Xdate','X 日期分流'),('Xactor','X 人物纠偏'),('Xdateactor','X 日期分流与人物纠偏')]:
    z=Counter((r["id"][0],route(r,mode)) for r in rows)
    c,w,h,b=z["P","C"],z["P","W"],z["P","R"],z["N","W"]
    assert c+w+h==1533 and b+z["N","R"]==446
    lines.append(f"|{label}|{c}|{c/1533:.2%}|{h/1533:.2%}|{w}|{b}|{b/446:.2%}|")
    if mode=="Xdateactor":
        for r in rows:
            if route(r,mode)!=route(r,'X'):
                out.append(dict(id=r['id'],question=r['question'],candidate=r['trace']['candidate'],before=route(r,'X'),after=route(r,mode)))
lines+=["","X 中 21 道 When 题仅 5 道为负样本，均已被 v0.9 拒答。分流结果不可直接外推。应先核对主体与阶段，再用确定性日期校验，不要生产环境无条件放行 When。人物纠偏降低的是严格口径下的误答，不等同于修复事实错误。所有选择均为事后回放，需新样本验证。","","[策略变化明细](routing_delta.json) · [132 题完整原文与笔记](audit132.jsonl)","","## 逐题说明","","|编号|标志|主因|纠正前提|复核依据|","|---|---|---|---|---|"]
with (root/"audit132.jsonl").open("w",encoding="utf8") as fp:
    for k,(c,corrected,why) in labels.items():
        x=cases[k]
        lines.append(f"|{k}|{flag(x['r'])}|{names[c]}|{'是' if corrected else '—'}|{why}|")
        print(json.dumps(dict(**x,reason=names[c],corrected=corrected,review=why),ensure_ascii=False),file=fp)
(root/"routing_delta.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf8")
(root/"REVIEW.md").write_text("\n".join(lines)+"\n",encoding="utf8")
print("\n".join(l for l in lines[:49] if l.startswith('|')))
