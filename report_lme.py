from longmem_rc import root,json,refusal,arms,validate,src
from collections import Counter
from math import comb
from statistics import mean
names={"multi-session":"跨会话","temporal-reasoning":"时间推理","knowledge-update":"知识更新","single-session-user":"单会话用户","single-session-assistant":"单会话助手","single-session-preference":"偏好"}
def scored(a,r):return r["correct"][a]
def exact(w,l):
    return min(1,2*sum(comb(w+l,i) for i in range(min(w,l)+1))/2**(w+l))
def build():
    rows=list(map(json.loads,(root/'results.jsonl').read_bytes().splitlines()))
    assert len({r["id"] for r in rows})==len(rows)
    counts=Counter(x['trace']['via'] for x in rows)
    print(len(rows),counts)
    if len(rows)<500:return
    validate()
    original=json.loads(src.read_bytes())
    ids=[x["question_id"] for x in original]
    assert len(rows)==500 and set(ids)=={r["id"] for r in rows}
    rows.sort(key=lambda x:ids.index(x["id"]))
    for r,x in zip(rows,original):
        assert r['question']==x['question'] and x['answer']==r['target'] and r['category']==x['question_type']
        assert all(r["correct"][a] in (0,1) for a in arms)
    pos=[r for r in rows if not r["absent"]]
    neg=[r for r in rows if r["absent"]]
    assert len(pos)==470 and len(neg)==30
    sets={"全部":rows,"可回答":pos,**{n:[r for r in pos if r["category"]==k] for k,n in names.items()},"无答案":neg}
    lines=["# LongMemEval-S 独立回归","",
      "使用 [LongMemEval 官方仓库](https://github.com/xiaowu0162/LongMemEval) 发布的 [cleaned S 版本](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned)，数据指纹 d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442。RC2 在评测前冻结，运行前后核对 [快照](../closerouter/rc2_frozen/manifest.json)。","",
      "每题新建独立记忆库，原始发言按日期入库，Graph 取前五条。输入只含题面、问题时间、对话角色、发言和匿名轮次。三组共享检索与 Qwen3.8 Flash 候选。v0.9 只核验恢复答案，RC 使用选择性核验与上下文恢复（没有图片描述），RC2 再检查对象和主体。无 LoCoMo 式真实姓名，提问以第一人称为主。","",
      "参考[官方判分脚本](https://github.com/xiaowu0162/LongMemEval/blob/main/src/evaluation/evaluate_qa.py)改写分类判分指令。标准拒答按题型直接计分，其他答案由 DeepSeek V4 Flash 评分，包括自然语言拒答。它同时担任核验模型，存在相关偏差。非官方 GPT-4o 分数。总正确数含无答案题，六类明细排除 _abs。","",
      "## 正确数和准确率","","|类别|数量|v0.9|RC|RC2|","|---|---:|---:|---:|---:|"]
    for k,rs in sets.items():
        c=[sum(scored(a,r) for r in rs) for a in arms]
        lines.append(f"|{k}|{len(rs)}|"+"|".join(f"{v} ({v/len(rs):.2%})" for v in c)+"|")
    lines+=["","## 拒答与误答","","|版本|可答题拒答|可答题误答|实际作答正确率|无答案标准拒答|无答案裁判认可|负样本误答|","|---|---:|---:|---:|---:|---:|---:|"]
    for a in arms:
        h=sum(refusal(r["answers"][a]) for r in pos)
        c=sum(scored(a,r) for r in pos)
        j=sum(scored(a,r) for r in neg)
        strict=sum(refusal(r["answers"][a]) for r in neg)
        lines.append(f"|{a}|{h} ({h/470:.2%})|{470-h-c}|{c/(470-h):.2%}|{strict} ({strict/30:.2%})|{j} ({j/30:.2%})|{30-j}|")
        (root/(a+".jsonl")).write_text("".join(json.dumps(dict(question_id=r['id'],hypothesis=r["answers"][a]))+"\n" for r in rows))
    lines+=["","## 相对 v0.9 的配对变化","","|分组|版本|输出变化|新增正确|损失正确|双侧精确 McNemar p|","|---|---|---:|---:|---:|---:|"]
    for n,rs in sets.items():
        for a in arms[1:]:
            w=sum(r['correct'][a]>r['correct']['v09'] for r in rs)
            l=sum(r['correct'][a]<r['correct']['v09'] for r in rs)
            changed=sum(r['answers'][a]!=r['answers']['v09'] for r in rs)
            lines.append(f"|{n}|{a}|{changed}|{w}|{l}|{exact(w,l):.4g}|")
    lines+=["","## 前五条覆盖与 RC2 表现","","覆盖指包含全部标注会话，不保证包含会话内的关键句。相关性不能证明因果。","","|类型|齐全|齐全准确率|缺失准确率|","|---|---:|---:|---:|"]
    for n,rs in list(sets.items())[1:-1]:
        covered=[r for r in rs if r['coverage']==1]
        missing=[r for r in rs if r['coverage']!=1]
        acc=lambda a:f"{mean(x['correct']['RC2'] for x in a):.2%}" if a else "—"
        lines.append(f"|{n}|{len(covered)}/{len(rs)}|{acc(covered)}|{acc(missing)}|")
    signals=Counter(k for r in rows for k in r["trace"]["signals"])
    lines+=["",f"RC 路径 {dict(counts)}。RC2 触发次数 {dict(signals)}。无答案仅 30 题，每题占 3.33 个百分点。未做多重比较校正。","",
      "从 memo-field 目录执行 python lme_graph.py、python longmem_rc.py、python report_lme.py。数据路径 .cache/lme_s.json。第二步默认只读缓存，--execute 才发起缺失的请求。各版本同名 JSONL 可用于外部复判。","",
      "## 输出变化逐题明细","","|编号|类型|问题|v0.9|RC|RC2|参考|","|---|---|---|---|---|---|---|"]
    for r in rows:
        if len(set(r["answers"].values()))>1:
            lines.append("|"+"|".join(str(x).replace("|","／").replace("\n"," ") for x in [r["id"],r["category"],r["question"],*[r["answers"][a] for a in arms],r['target']])+"|")
    (root/"REPORT.md").write_text("\n".join(lines),encoding="utf8")
    print("\n".join(lines[8:30]))
if __name__=='__main__':build()
