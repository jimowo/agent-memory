"""Produce paired tables from complete checkpoints only. No inference or network."""
from optimize_v014 import *
from report_lme import exact
from beam_v014 import categories,dataset

labels=dict(zip(categories,["事件排序","跨会话","时间推理","偏好","无答案"]))
variants="B FP FPG liteFP liteFPG FTP FTPG liteFTP liteFTPG".split()
def table(lines,header,rows):
    lines.extend(["","|"+"|".join(header)+"|","|"+"|".join(["---"]*len(header))+"|"])
    for row in rows:
        assert len(row)==len(header)
        lines.append("|"+"|".join(map(str,row))+"|")
    lines.append("")

def report():
    lock()
    lines=["# v0.14 · 补检降本与聚合改答校验","",
      "v0.13 的 FP 和 FTP 已按题冻结，见 frozen/sha256.json。B 是 v0.12 ARS。FP 增加缺失事实补检和偏好阅读，FTP 再增加 Top 30 二读。lite 只对原路由中拒答、建议、排序和部分时间问法扫描剩余用户发言，仍可独立二读。G 只核对以数字或金额开头且数值变化的计数、合计类改答，检查时间、归属、去重和处置。核对失败回退 B。核对使用同一回答模型，程序检查引用有效性及与改答引用的交集，未做独立算术证明。",
      "", "回答经 CloseRouter 调用 cannbot-qwen3.8-flash，裁判请求 deepseek-v4-flash。相同问题和回答共用评分。按题列出相对 FTP 的新增正确和退步，p 为双侧精确 McNemar 检验，未校正多重比较。BEAM 同一历史内问题相关，p 仅供描述。"]
    old=index(dest/"paired.jsonl")
    lines[1:1]=["","建议将 liteFTP 保留为准确率优先候选，liteFP 保留为低用量候选。两者在 LongMemEval-S 分别为 468/500 和 465/500，均保住 25 道原优势题。BEAM 分别为 103/200 和 104/200，原始 B 为 103/200。相对 FTP 的分差很小，没有可靠证据支持准确率可泛化提升。两套数据均显示按需扫描减少了首答后的 token 用量。",
        "", "暂不默认开启 G。在 liteFTP 上加 G 恢复一题又误拦一题，外部题得分不变。下一轮优先验证无答案题所问属性是否有直接证据，以及事件排序中目标事件的选择与首次提及位置。BEAM 本轮已用于分析，后续在这些题上迭代应视为回归。"]
    beamdata=dataset()
    paired=[]
    for folder,src,title in [("long",old,"LongMemEval-S 回归"),("beam",beamdata,"BEAM 100K 外部验证")]:
        long=folder=="long"
        rows=index(out/folder/"results.jsonl")
        assert rows.keys()==src.keys()
        neg={i for i,x in src.items() if (x["ab"] if long else x["question_type"]=="abstention")}
        assert len(neg)==(30 if long else 40)
        pos=rows.keys()-neg
        lines+=["","## "+title,""]
        if long:
            lines+=["调优和评测使用相同题目。沿用冻结自动评分。负样本回答均与各自 FP 或 FTP 原答一致，复核误答也沿用原判。Mem0 GPT-5 分歧组沿用 v0.12 的固定划分。"]
            for i,r in rows.items():
                for a in variants:
                    ref="B" if a=="B" else ("FTP" if "T" in a else "FP")
                    if i in neg or a in ("B","FTP","FP"):
                        assert r["answers"][a]==old[i][ref]["answer"]
                        assert r["correct"][a]==old[i][ref]["score"]
                        if i in neg:assert old[i][ref]["review"]==old[i][ref]["score"]
        else:
            lines+=["数据来自 [Mohammadta/BEAM](https://huggingface.co/datasets/Mohammadta/BEAM)（CC BY-SA 4.0）。100K 分片取 20 段历史，每段预选 5 类末尾问题各 2 道。仅使用对话角色、内容与会话日期，以末次会话日期为提问日，时间统一为中午。题型和 rubric 不参与检索和作答。根据题目和 rubric 做严格二元判分，固定拒答仅在无答案题上得分。未覆盖中途提问等其余任务，不是 BEAM 官方全榜分数。"]
            assert Counter(x["category"] for x in rows.values())==Counter({c:40 for c in categories})
            fallback=[i for i,r in rows.items() if r["trace"].get("invalid_filter_fallback")]
            if fallback:
                lines+=["","过滤后生成多次未返回有效输出，以下题目所有方案统一回退至未过滤首答，再执行后续流程。题目保留在分母内。"+"、".join(fallback)]
            for i,r in rows.items():
                failed=sum(t.get("invalid_review_fallback",False) for t in r["traces"].values())
                if failed:lines+=["",f"{i} 有 {failed} 组二读上下文在重试后仍无有效输出，对应分支保留首答。用量表不含失败和重试的额外开销。"]
        def score(a,ids):return sum(rows[i]["correct"][a] for i in ids)
        def metrics(a):
            w=sum(r["correct"][a]>r["correct"]["FTP"] for r in rows.values())
            l=sum(r["correct"][a]<r["correct"]["FTP"] for r in rows.values())
            err=len(neg)-score(a,neg)
            return [a,score(a,rows),f"{score(a,rows)/len(rows):.2%}",score(a,pos),
                    sum(lm.refusal(rows[i]["answers"][a]) for i in pos),err,f"{err/len(neg):.2%}",w,l,f"{exact(w,l):.4f}"]
        table(lines,["方案",f"正确/{len(rows)}","准确率",f"可答正确/{len(pos)}","可答固定拒答","负样本误答","误答率","新增正确","退步","p","相对 FTP 改答数"],(metrics(a)+[sum(r["answers"][a]!=r["answers"]["FTP"] for r in rows.values())] for a in variants))
        if long:
            regress=[i for i,r in rows.items() if r["correct"]["B"]>r["correct"]["FTP"]]
            assert len(regress)==4
            table(lines,["方案","恢复失分/35","保住优势/25","其余正确/440","恢复原退步/4"],([a,*[score(a,[i for i in rows if src[i]["group"]==g]) for g in ("loss","win","rest")],score(a,regress)] for a in variants))
            lines+=["4 道回归分别涉及鱼缸是否处置、首饰估价是否证明购入、烘焙是否落在时间窗内、活动总额是否属于个人筹款。FTP 加 G 恢复鱼缸和筹款，liteFTP 单独恢复后三道，叠加恢复全部 4 道。相对 FTP，liteFTPG 在研讨会费用题只找到 200 美元，漏掉 20 和 500 美元。乐器题的二读答对 4 件，但校验漏掉一把吉他并回退到 3 件。负样本仍错在 a96c20ee_abs，回答 Harvard University。"]
        else:
            table(lines,["方案",*[labels[c]+"/40" for c in categories]],([a,*[score(a,[i for i,r in rows.items() if r["category"]==c]) for c in categories]] for a in variants))
            ranks=index(out/"beam/ranks.jsonl")
            ordering=[i for i in rows if rows[i]["category"]=="event_ordering"]
            def covers(i,expanded):
                order=ranks[i]["order"]
                refs=order[:depth(src[i]["question"])]
                if expanded and rows[i]["full_scan"]:refs=order[:30]+rows[i]["recall"]
                return len({k.partition(":")[0] for k in refs})==len(src[i]["haystack_sessions"])
            lines += [
                f"排序题中，原始候选触及全部会话的有 {sum(covers(i,False) for i in ordering)}/40，FTP 二读候选有 {sum(covers(i,True) for i in ordering)}/40。这里每个会话有任意一条发言就算触及，不代表命中了所有目标事件。严格评分不能区分漏一个节点和完全错误，建议另测事件覆盖率和已匹配事件的相对顺序。",
                "",
                "负样本抽查：17-abstention-0 问减压的具体技巧，FTP 给出每日练习时间。1-abstention-1 问过去项目，FTP 描述当前项目。7-abstention-1 的标注认为没有课上主题，用户发言 D0:42 确实提及 Michele 布置的文章，但未明确证明指定时段的课堂内容，列为歧义，维持原判。"]
        lines+=["","### 首答之后的推理用量","",
                "按各方案单独运行累计成功调用的用量，含缓存命中，排除首答、检索和评分。节省按相对 FTP 的输入与输出 token 总和估算，不等同于账单降幅。"]
        def usage(a):return list(map(sum,zip(*(r["expense"][a] for r in rows.values()))))
        def cost(a):
            u=usage(a)
            return [a,sum(r["lite_scan" if a.startswith("lite") else "full_scan"] for r in rows.values()),*u,f"{1-sum(u[1:])/sum(usage('FTP')[1:]):.1%}"]
        table(lines,["方案","扫描题数","调用","输入","输出","节省"],map(cost,variants[1:]))
        for i,r in sorted(rows.items()):
            paired.append(dict(dataset=folder,id=i,category=src[i]["category" if long else "question_type"],question=src[i]["question"],correct=r["correct"],answers=r["answers"]))
    lines+=["## 复现","",
        "在 memo-field 目录使用本地模型缓存和原始数据运行下列命令。BEAM 适配器需要 duckdb，读取 .cache/beam100.parquet 并校验 SHA-256。单独使用候选可调用 optimize_v014.evaluate，指定 only='liteFTP' 等名称，跳过其他方案的模型调用。默认消融模式共享各分支的中间结果。",
        "", "~~~powershell","python -X utf8 -m unittest -q","python -X utf8 optimize_v014.py --verify","python -X utf8 verify_v014.py","python -X utf8 beam_v014.py --verify","python -X utf8 eval_beam_v014.py --verify","python -X utf8 report_v014.py","~~~"]
    (out/"paired.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in paired),encoding="utf8")
    (out/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    paths=[*Path().glob("*v014.py"),Path("lock_v013.py"),out/"frozen/sha256.json",out/"REPORT.md",out/"paired.jsonl",out/"long/results.jsonl",*sorted((out/"beam").glob("*.jsonl")),out/"long/usage.jsonl"]
    (out/"manifest.json").write_text(json.dumps({f.as_posix():sha(f) for f in paths},indent=2))
if __name__=="__main__":report()
