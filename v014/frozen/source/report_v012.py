"""Post-hoc paired scoring with explicit review of nonstandard negative answers."""
from rank_v012 import inputs,root,read,sha,validate,lm,json,Path,cats
from lme_v012 import arms,depth
from report_lme import exact,names
from error_cases import marked
from statistics import mean
from collections import Counter
from selective_v012 import audit
variants=[("base","B"),("A","A"),("R","R"),("AR","AR")]
order=["B","A","R","V","AV","RV","AR","ARV","S","AS","RS","ARS"]

def unique(path):
    rows=read(path)
    records={r["id"]:r for r in rows}
    assert len(rows)==len(records)==350,path
    return records

def collect():
    data,graph,old,base=inputs()
    results=unique(root/"results.jsonl")
    checks=unique(audit/"checks.jsonl")
    ranks=unique(root/"ranks.jsonl")
    manual={(r["id"],r["answer"]):r for r in read(root/"manual.jsonl")}
    rows=[]
    for i,x in data.items():
        ab=i.endswith("_abs")
        gold=set() if ab else set(marked(x))
        row=dict(id=i,category="abs" if ab else x["question_type"],question=x["question"],reference=x["answer"])
        assert results[i]["rows"]["base"]["answer"]==base[i]["answer"]
        for a,label in variants:
            r=results[i]["rows"][a]
            check=checks[i]["checks"][a]
            refs=r["refs"]
            assert refs==ranks[i]["expanded" if "R" in a else "original"][:depth(x["question"]) if "A" in a else 10]
            for suffix,blocked in [("",False),("V",r["answer"]!=r["guarded"]),("S",check["block"])]:
                name=(label if label!="B" or not suffix else "")+suffix
                p="insufficient information" if blocked else r["answer"]
                score=int(ab) if blocked else r["correct"]
                if suffix=="V":assert r["safe_correct"]==score and p==r["guarded"]
                if ab:
                    ok=1 if lm.refusal(p) else manual[i,p]["ok"]
                else:ok=score
                row[name]=dict(answer=p,correct=score,reviewed=ok,refusal=int(lm.refusal(p)),k=len(refs),
                              blocked=blocked,hits=len(gold.intersection(refs)),full=int(gold<=set(refs)) if not ab else None)
        assert row["B"]["correct"]==base[i]["correct"]
        rows.append(row)
    return rows

def table(lines,title,header):
    lines.extend(["","## "+title,"","|"+header+"|","|"+"---|"*(header.count("|")+1)])
def line(*args):
    return "|"+"|".join(str(x).replace("|","/").replace("\n"," ") for x in args)+"|"
def pair(rows,a,b):
    return tuple(sum(r[a]["correct"]-r[b]["correct"]==delta for r in rows) for delta in (1,-1))
def build():
    rows=collect()
    pos=[r for r in rows if r["category"]!="abs"]
    neg=[r for r in rows if r["category"]=="abs"]
    assert len(pos)==320 and len(neg)==30 and sum(r["B"]["correct"] for r in pos)==270
    assert sum(r["B"]["reviewed"] for r in neg)==27
    (root/"paired.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
    lines=["# v0.12 · LongMemEval-S 全量配对消融","",
    "复用 [v0.11 冻结快照](../v011/hybrid_frozen/sha256.json)及[负样本审计](../v011/audit/REPORT.md)，另存负样本输入哈希。Graph 和向量各前 50 不变。候选重排使用硅基流动 Qwen3-Reranker-4B。CloseRouter 负责回答、核验与评分，沿用 cannbot-qwen3.8-flash 和 deepseek-v4-flash。相同请求复用缓存，同一题同一回答复用原分。标注、题型和是否有答案只用于抽样及事后评估。",
    "",
    "- B 表示 v0.11，RRF 30，读取前 10。组合名由下述开关组成。",
    "- A 根据题面选择证据条数。计数、汇总、排序等取 20，时间、比较及多条件取 15，其余取 10。优先匹配 20，具体规则见 [depth](../lme_v012.py)。",
    "- R 保留 RRF 原前 30，在总计 50 个候选中分别保护最多 14 个向量独有和 6 个 Graph 独有候选，余位按原融合分补足，重新重排。保留配额依据上一轮单路损失分配。本组同时改变深度和保护策略。",
    "- V 为初版前提与零值校验，检查缺词、前提不符标记、比较和零值。DeepSeek 判为替换或无依据则转标准拒答。",
    "- S 是看到早期误拦截后追加的保守校验。常规风险先由 V 筛查，比较、零值及 X 类直接复核。Qwen 需给出问题与用户原话中的不同对象或事件短语并通过字面校验才拦截。零值须提供可核对的用户原话。S 和 V 是两种替代策略，均只可改为拒答。",
    "",
    "初始八组为 B、A、R、V、AV、RV、AR、ARV，另四组为探索性追加。同题集曾用于误差分析，结果不能视作全新盲测。目标为 320 题至少 279 题正确，30 道无答案按人工口径最多 3 道误答。标准拒答使用 RC2 规则。人工复核只处理负样本的非标准回答，要求未知不能当作零，允许明确指出缺项的有据部分答案。"]
    lines.extend(["","## 结论与使用边界","",
        "三项组合 ARS 答对 282/320，准确率 88.125%，负样本误答 1/30。相对基线新增正确 15 题，损失 3 题。跨会话净增 9，时间推理净增 3，知识更新持平。23 题新齐全，9 题恢复、1 题退步，净增 8。其余净增 4 来自两次首轮都未齐全的题。","",
        "A 单独净增 13，其中 12 来自读取 20 条的分层。未测试所有题固定读取 20 条，不能把收益全部归于自适应策略。R 加在 A 上有 6 胜 6 负，缺少独立净收益。A 与 AR 都能达到 88.44%，负样本误答 3/30，已到允许上限。",
        "",
        "初版 ARV 误拦 191 道正确答案，不能作为发布候选。追加的 ARS 对公交与火车错配、未知次数答零均成功拒答，漏放了把论文海报会议当作本科课程项目的 Harvard University。可答题中拦下一次无依据的零值，另把答对的杂志订阅题改为拒答。","",
        "优先保留 ARS 作为三项组合候选。若倾向减小重排开销，可并行保留 AS。AS 负样本本轮零误答，但误拦了鱼缸数、首次订单折扣和遇见果酱摊主顺序三道按原裁判答对的题。AS 和 ARS 差 2 题，不足以确认扩容稳定获益。每道负样本占 3.33 个百分点，建议用独立负样本验证后再决定默认配置。","",
        "附加校验的短语命中仅能确认原话存在，不能保证冲突成立。建议优先单测限定词错配、同义改写和零值依据。尚未切换默认服务版本。"])
    table(lines,"总体","方案|答对|准确率|答题集拒答|答题集误答|证据齐全|平均条数|负样本标准拒答|原裁判误答|人工误答|人工误答率|达标")
    for a in order:
        c=sum(r[a]["correct"] for r in pos)
        abst=sum(r[a]["refusal"] for r in pos)
        bad=sum(1-r[a]["reviewed"] for r in neg)
        lines.append(line(a,c,f"{c/320:.3%}",abst,320-c-abst,sum(r[a]["full"] for r in pos),
            f"{mean(r[a]['k'] for r in pos):.2f}",sum(r[a]["refusal"] for r in neg),sum(1-r[a]["correct"] for r in neg),bad,f"{bad/30:.2%}","是" if c>=279 and bad<=3 else "否"))
    table(lines,"分项答对数","组别|跨会话 / 121|时间推理 / 127|知识更新 / 72")
    for a in order:lines.append(line(a,*[sum(r[a]["correct"] for r in pos if r["category"]==c) for c in cats]))
    table(lines,"可回答题配对变化","对照|实验|新增正确|损失正确|净增|准确率变化（百分点）|双侧精确 McNemar p")
    for b,a in [("B",a) for a in order[1:]]+[("A","AR"),("R","AR"),("AR","ARV"),("AR","ARS"),("AS","ARS")]:
        w,l=pair(pos,a,b)
        lines.append(line(b,a,w,l,w-l,f"{(w-l)*100/320:+.2f}",f"{exact(w,l):.4g}"))
    lines.append("\n配对检验未进行多重校正。30 道负样本每道对应 3.33 个百分点。")
    table(lines,"自适应分层","读取条数|可答题数|B 正确|A 正确|R 正确|AR 正确|ARS 正确|负样本数")
    for k in (10,15,20):
        group=[r for r in pos if r["A"]["k"]==k]
        lines.append(line(k,len(group),*[sum(r[a]["correct"] for r in group) for a in ["B","A","R","AR","ARS"]],sum(r["A"]["k"]==k for r in neg)))
    table(lines,"校验带来的变化","方案|正确转拒答|误答转拒答|负样本误答转拒答|合格部分回答转拒答")
    for _,b in variants:
        for suffix in ("V","S"):
            a=("" if b=="B" else b)+suffix
            lines.append(line(a,*[sum(r[a]["blocked"] and r[b]["reviewed"]==v for r in group) for group,v in [(pos,1),(pos,0),(neg,0),(neg,1)]]))
    table(lines,"相对基线的标注齐全变化","组别|新齐全|其中原错转对|其中原对转错|失去齐全|其中原对转错|齐全仍错")
    for a in ["A","R","AR","ARS"]:
        gain=[r for r in pos if r[a]["full"]>r["B"]["full"]]
        loss=[r for r in pos if r[a]["full"]<r["B"]["full"]]
        lines.append(line(a,len(gain),*pair(gain,a,"B"),len(loss),pair(loss,a,"B")[1],sum(r[a]["full"] and not r[a]["correct"] for r in pos)))
    table(lines,"证据覆盖与翻转","组别|初始标注发言齐全状态|题数|由错转对|由对转错|净增")
    for a in ["A","R","AR","ARS"]:
        for x,y,label in [(0,1,"新齐全"),(1,1,"始终齐全"),(0,0,"始终不齐"),(1,0,"失去齐全")]:
            group=[r for r in pos if r["B"]["full"]==x and r[a]["full"]==y]
            w,l=pair(group,a,"B")
            lines.append(line(a,label,len(group),w,l,w-l))
    table(lines,"ARS 相对基线的全部翻转","题号|问题|参考|B|ARS|标注命中变化|正确性变化")
    for r in pos:
        if r["B"]["correct"]!=r["ARS"]["correct"]:
            lines.append(line(r["id"],r["question"],r["reference"],r["B"]["answer"],r["ARS"]["answer"],
                              str(r["B"]["hits"])+" → "+str(r["ARS"]["hits"]),"恢复" if r["ARS"]["correct"] else "退步"))
    table(lines,"无答案非标准回答逐条复核","题号|问题|回答|人工合格|依据|出现组别")
    for m in read(root/"manual.jsonl"):
        r=next(r for r in neg if r["id"]==m["id"])
        lines.append(line(m["id"],r["question"],m["answer"],m["ok"],m["note"]," ".join(a for a in order if r[a]["answer"]==m["answer"])))
    table(lines,"新增成功请求用量","环节|返回模型名|次数|输入或总 tokens|输出 tokens")
    for title,path in [("重排",root/"sf.jsonl"),("回答、评分与 V",root/"usage.jsonl"),("S 复核",audit/"usage.jsonl")]:
        calls=read(path)
        for model in sorted(set(z[0] for z in calls)):
            c=[z for z in calls if z[0]==model]
            lines.append(line(title,model,len(c),sum(z[1] or 0 for z in c),sum(z[2] or 0 for z in c if len(z)>2) or "—"))
    lines.extend(["","用量仅包括日志中的新请求，缓存命中不重复计费。","",
        "[配对结果](paired.jsonl) · [原始轨迹](results.jsonl) · [复核原文](selective/checks.jsonl) · [候选排序](ranks.jsonl)","",
        "## 复现","","在 memo-field 目录使用原始数据和本地缓存。前三条使用 --verify 在离线模式逐条重放，首次生成时将 --verify 改为 --execute。人工复核文件仅用于生成报告。","",""+chr(96)*3+"powershell","python -X utf8 rank_v012.py --verify","python -X utf8 lme_v012.py --verify","python -X utf8 selective_v012.py --verify","python -X utf8 report_v012.py","python -X utf8 -m unittest -q",chr(96)*3])
    (root/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    files=list(Path(".").glob("*v012.py"))+list(root.rglob("*.jsonl"))+[root/"REPORT.md",root/"negative_inputs.json",Path("v011/hybrid_frozen/sha256.json")]
    (root/"manifest.json").write_text(json.dumps({p.as_posix():sha(p) for p in files},indent=2))
    validate()
if __name__=="__main__":build()
