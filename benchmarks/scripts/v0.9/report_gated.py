from gated_v09 import root,read,refusal,meter,old,items
from collections import Counter

def loadset(n):
    batches=[list(read(root/(n+s+".jsonl"))) for s in ("","_context","_independent")]
    assert all(len(b)==(50 if n=="negative" else 1533) for b in batches)
    for a,b,c in zip(*batches):
        assert a['question']==b['question']==c['question']
        assert a['answers'][:2]==b['answers'][:2]==c['answers'][:2]
    return batches

pos,neg=map(loadset,["positive","negative"])
assert sorted(r['i'] for r in pos[0])==list(range(1,1534))
lines=["# v0.9 按需补检验证","",
"temporal_v09.respond 默认先执行时间解析与拦截复查，仅仍拒答且有时间线索才补检。strict='independent' 对新增回答再核验，失败维持拒答，不循环补检。历史全组合实验显式启用 ablation。","",
"固定 v0.8 Rerank 的 1533 条决策，逐条确认默认输出等于此前 AC 拒答才用 ABC 的模拟结果。补检调用从 521 次降至 70 次。冻结原分，拒答算未答对，不算实质误答。无答案题复用 v0.8 固定随机抽取的 50 道 category 5 及 Graph 前五证据，任何实质回答都计误答。","",
"|策略|时间答对|其余答对|总答对|准确率|拒答|误答/全题|误答/作答|拒→错|对→错|负样本误答|","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
for label,k,j in [('v0.8',0,0),('按需补检',0,1),('严格二选一',0,2),('相邻上下文',1,2),('独立核验',2,2)]:
    a=pos[k]
    correct=sum(x['correct'][j] for x in a)
    time=sum(x['correct'][j] for x in a if x['time'])
    answered=sum(not refusal(x['answers'][j]) for x in a)
    wrong=[x for x in a if not refusal(x['answers'][j]) and not x['correct'][j]]
    assert len(wrong)==answered-correct
    lines.append(f"|{label}|{time}|{correct-time}|{correct}|{correct/15.33:.2f}%|{1533-answered}|{len(wrong)} ({len(wrong)/15.33:.2f}%)|{len(wrong)/answered:.2%}|{sum(refusal(x['answers'][0]) for x in wrong)}|{sum(x['correct'][0] for x in wrong)}|{sum(not refusal(x['answers'][j]) for x in neg[k])}/50|")
lines+=["","严格二选一与相邻上下文核验使用回答模型 Qwen3.5-35B-A3B。独立核验使用 DeepSeek-V3.2，查看来源前后两轮及原五条，不读参考答案。它也用于历史评分，因此并非独立评审。50 题属重复使用的诊断集，不能证明泛化。独立核验仍多错一道，Andrew 询问如何护理狗，Audrey 回答定期梳理，模型把回答归给提问者。","",
"运行 python -X utf8 gated_v09.py 后运行 python -X utf8 report_gated.py。默认读缓存，前者加 --execute 允许联网。新增费用估算 %.3f 元。"%meter.spent,"","## 拒答转误答逐题复核",""]
notes={int(i):(c,d) for i,c,d in (s.split(" ",2) for s in (root/"review.txt").read_text(encoding="utf-8-sig").splitlines())}
bad=[x for x in pos[2] if refusal(x["answers"][0]) and not refusal(x["answers"][1]) and not x["correct"][1]]
assert len(bad)==len(notes)==22 and {x['i'] for x in bad}==set(notes)
lines+=["，".join(f"{c} {n}" for c,n in Counter(c for c,d in notes.values()).items())+"。表达等价为疑似评分问题，不改原分。",""]
for x in sorted(bad,key=lambda x:x["i"]):
    i=x['i']
    t=x['trace']
    k=t['raw'].split('|')[0].strip() if 'supplement' in t else t['support']
    c,d=notes[i]
    lines+=[f"### {i} · {c} · "+("补检" if 'supplement' in t else "复查")+" · "+("拦截" if refusal(x['answers'][2]) else "放行"),"",x["question"],"",f"候选 {x['answers'][1]} ｜ 参考 {old[i]['target']}","",d,""]
    for ref in dict.fromkeys([k,t.get('parsed',{}).get('ref',k)]+old[i]['gold']):
        doc=items[i-1][1][ref]
        lines+=['> '+ref+' '+doc['date']+' '+doc['text'].replace('\n',' '),""]
(root/"REPORT.md").write_text("\n".join(lines),encoding='utf8')
print("\n".join(lines[6:13]))
