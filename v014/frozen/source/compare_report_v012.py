from mem0_v012 import *
from report_lme import exact
from collections import Counter
import hashlib
def table(doc,title,header):
    doc.extend(["","## "+title,"","|"+header+"|","|"+"---|"*(header.count("|")+1)])
def line(*args):
    return "|"+"|".join(str(k).replace("|","/").replace("\n"," ") for k in args)+"|"
def fmt(rows):
    return f"{sum(rows)}/{len(rows)} ({sum(rows)/len(rows):.1%})"
def report():
    freeze()
    data={x["question_id"]:x for x in json.loads(lm.src.read_bytes())}
    ext=external(data)
    grades=read(work/"mem0/grades.jsonl")
    old={r["id"]:r for r in read(root/"paired.jsonl")}
    extra={r["id"]:r for r in read(work/"extra.jsonl")}
    assert not old.keys()&extra.keys() and len(extra)==150 and (old|extra).keys()==data.keys()
    both=old|extra
    candidates=["ARS","AS"]
    scores={a:{i:r[a]["correct"] for i,r in both.items()} for a in candidates}
    labels={"ARS":"memo-field ARS","AS":"memo-field AS",**{a:"Mem0 · "+n for a,n in names.items()}}
    for a in names:
        scores[a]={}
        for r in grades:
            if a not in r["models"]:continue
            i=r["id"]
            assert i not in scores[a] and hashlib.sha256(ext[a][i][0].encode()).hexdigest()==r["answer_hash"]
            scores[a][i]=r["correct"]
        assert scores[a].keys()==data.keys()
    assert [sum(d[1] for d in ext[a].values()) for a in names]==[455,449,443,443]
    ids=list(data)
    absids=[i for i in ids if i.endswith("_abs")]
    hard=[i for i in old if i not in absids]
    types=["multi-session","temporal-reasoning","knowledge-update","single-session-user","single-session-assistant","single-session-preference"]
    groups=[[i for i in ids if data[i]["question_type"]==c] for c in types]
    assert list(map(len,groups))==[133,133,78,70,56,30]
    def total(a,g):return sum(scores[a][i] for i in g)
    def pct(a,g):return f"{total(a,g)/len(g):.2%}"
    doc=["# memo-field v0.12 与开源记忆系统对照","",
        "保留两套[候选快照](../../v012/candidates)。AS 用自适应 10/15/20 条证据与保守校验，ARS 同时把 RRF 候选从 30 扩到 50 并保护单路证据。没有切换默认服务。补测前锁定配置，复用既有 350 题，补跑 150 题。前 350 题已用于开发，补测题在 RC2 评测中也出现过。","",
        "数据为 [LongMemEval-S cleaned](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) 全部 500 题。每题 0 或 1 分。两候选使用 Qwen3.8 Flash 回答，沿用内部 DeepSeek V4 Flash 分类裁判，标准拒答使用原确定性规则。比较表统一使用自动分。无答案的人工复核见后文。"]
    doc.extend(["","## 结论","","ARS 448/500，AS 446/500。两版分别独赢 14、12 题，配对 p=0.845。保留两个候选。ARS 总分略高，AS 每题重排 30 条，比 ARS 少 40% 候选，且本轮无答案题全部通过。候选数降幅不等于整套系统节费比例。","",
        "统一评分下，ARS 比 Mem0 GPT-5 抽取版少 10 题，具体为偏好和时间各少 6 题，用户少 3 题，助手多 2 题，更新多 3 题，跨会话持平。ARS 的 6 道偏好错误中有 4 道标准拒答，均未由最终 S 校验触发。建议先定位上游阅读、过滤和证据不足各自占比，再检查时间推理。","",
        "ARS 与 Mem0 GPT-5 抽取版有 60 道得分不同，见[逐题分歧](disagreements.jsonl)。配对 p=0.2451，现有结果不足以认定一方稳定领先，也不能证明两者等效。"])
    with (work/"disagreements.jsonl").open("w") as f:
        for i in ids:
            if scores["ARS"][i]!=scores["gpt5"][i]:
                print(json.dumps(dict(id=i,category=data[i]["question_type"],question=data[i]["question"],reference=data[i]["answer"],ARS=both[i]["ARS"]["answer"],ars_correct=scores["ARS"][i],mem0_correct=scores["gpt5"][i],source_id=i)),file=f)
    table(doc,"相同题号、相同裁判","系统与抽取配置|500 题|470 道可答|原三类 320|补测 150|无答案通过 / 30")
    for a in scores:
        doc.append(line(labels[a],*[fmt([scores[a][i] for i in g]) for g in [ids,[i for i in ids if i not in absids],hard,extra,absids]]))
    doc.extend(["","[Mem0 OSS 官方评测](https://github.com/mem0ai/memory-benchmarks#oss-with-different-extraction-models)提供[逐题记录](https://github.com/mem0ai/memory-benchmarks/tree/4b61c5d31b9c668a12b4f5e78064248a02c82d2b/results/oss)。选择含 cutoff_results 的 500 个唯一 ID。各组参考答案完全一致，有一道英文题面修正了 business 的拼写。重评统一采用本地题面。四组的抽取模型不同，均用 GPT-5 回答和原判，Top 200 条记忆的单位和本项目原始发言不同。仅重评其公开输出，未重跑其建库与检索。相同问题与回答复用分数。"])
    table(doc,"按原始六类划分，含各类无答案题","系统|跨会话 133|时间 133|更新 78|用户 70|助手 56|偏好 30")
    for a in scores:doc.append(line(labels[a],*[pct(a,g) for g in groups]))
    table(doc,"原三类可回答题，沿用 v0.12 分母","系统|跨会话 121|时间 127|更新 72")
    for a in scores:doc.append(line(labels[a],*[fmt([scores[a][i] for i in g if i in hard]) for g in groups[:3]]))
    table(doc,"仅改变裁判与评分规则","Mem0 抽取模型|原 GPT-5|统一评分|错转对|对转错")
    for a in names:
        doc.append(line(names[a],fmt([ext[a][i][1] for i in ids]),fmt(list(scores[a].values())),*[sum(scores[a][i]-ext[a][i][1]==t for i in ids) for t in [1,-1]]))
    table(doc,"500 题配对差异","前者|后者|仅前者正确|仅后者正确|净胜|双侧精确 McNemar p")
    for a,b in [("ARS","AS")]+[(a,b) for a in candidates for b in names]:
        w,l=[sum(scores[a][i]-scores[b][i]==t for i in ids) for t in [1,-1]]
        doc.append(line(labels[a],labels[b],w,l,w-l,f"{exact(w,l):.4g}"))
    doc.extend(["","多重比较未校正。统一裁判仍保留模型、记忆写入、候选预算、提示词和评测集调优程度等差异，不作检索架构优劣的因果解释。","",
        "负样本沿用上一轮逐题复核。ARS 误答 1 道，AS 误答 0 道。前者把哈佛论文会议当作本科项目展示，后者拦截了这次错配。两组均明确回答了番茄数量并说明辣椒数量未知，该题按部分回答合格。样本只有 30 道，未对外部系统做人审。"])
    table(doc,"公开复现参考，保留各自原始裁判","自托管系统|全量|跨会话|时间推理|知识更新")
    for t in [("EverOS",80.40,66.17,81.95,79.49),("Graphiti-Zep",79.80,67.67,74.44,79.49),("Hindsight",72.20,71.43,82.71,78.21),("MemMachine",63.60,39.85,55.64,75.64),("Cognee",51.80,37.59,47.37,51.28)]:
        doc.append(line(t[0],*[f"{z:.2f}%" for z in t[1:]]))
    doc.extend(["","上表取自 [OmniMemEval 全量复现](https://github.com/MemTensor/OmniMemEval/blob/main/docs/user_memory/benchmark_results/longmemeval.md)，[默认协议](https://github.com/MemTensor/OmniMemEval/blob/main/docs/user_memory/results.md)为 GPT-4.1 mini 回答、GPT-4o mini 评分。该表的 MemOS 为云服务，未作为开源实现纳入。Hindsight [官方 v0.4.19 单查询](https://hindsight.ai/articles/longmemeval-explained)使用 Gemini 回答和评判，报告 94.6%。不同模型和测试方式下同一系统的分数可相差很大，不将其混排为统一排行榜。","",
        "## 核验与产物","","[比较逐题分数](paired500.jsonl) · [AS 输出](AS.jsonl) · [ARS 输出](ARS.jsonl) · [新题处理轨迹](extra.jsonl) · [Mem0 评分记录](mem0/grades.jsonl) · [校验清单](manifest.json)","",
        "保留原缓存时在 memo-field 运行 python -X utf8 compare_v012.py --verify，随后运行 python -X utf8 compare_report_v012.py。Mem0 原始 JSON 保存在 .cache/oss12，在线来源与提交号见上。"])
    for a in candidates:
        with (work/(a+".jsonl")).open("w") as f:
            for i in ids:print(json.dumps(dict(question_id=i,hypothesis=both[i][a]["answer"])),file=f)
    with (work/"paired500.jsonl").open("w") as f:
        for i in ids:print(json.dumps(dict(id=i,category=data[i]["question_type"],abstention=i in absids,score={a:scores[a][i] for a in scores},original={a:ext[a][i][1] for a in names})),file=f)
    (work/"REPORT.md").write_text("\n".join(doc)+"\n",encoding="utf8")
    files=list(work.rglob("*.jsonl"))+[work/"REPORT.md",frozen/"sha256.json"]+[Path(".cache/oss12/longmemeval_"+a+".json") for a in names]+[Path(t+".py") for t in ("compare_v012","mem0_v012","compare_report_v012")]
    (work/"manifest.json").write_text(json.dumps({p.as_posix():sha(p) for p in files},indent=2))
if __name__=="__main__":report()
