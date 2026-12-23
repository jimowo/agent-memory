from review_v013 import *
from report_lme import names
from collections import defaultdict
labels=dict(检="检索缺失",偏="用户偏好推理",时="时间锚点与更新",拒="过度拒答",答="回答模型错误",判="裁判误判或疑似误判",标="标注前提冲突")
# Manually identified necessary inputs only. Include unmarked context, omit redundant and free events.
needed={7:["D9:6"],8:["D17:10"],9:["D10:0"],12:["D37:0"],16:["D26:0"],17:["D20:0"],18:["D33:2"],19:["D28:2"],20:["D26:8"],21:["D18:2","D22:0"],23:["D9:6","D14:0","D19:0"],24:["D23:0","D49:0"],25:["D38:0"],26:["D20:0"],29:["D35:0"],30:["D33:0"],31:["D30:0","D37:0"],32:["D46:0"]}
def line(*args):
    return "|"+ "|".join(str(v).replace("|","/").replace("\n"," ") for v in args)+"|"
def table(doc,title,h):
    doc.extend(["","## "+title,"","|"+h+"|","|"+"---|"*(h.count("|")+1)])
def pos(order,k):return order.index(k)+1 if k in order else None
def build():
    traces=read(dest/"trace.jsonl")
    notes=[s.split("|") for s in (dest/"notes.txt").read_text(encoding="utf-8-sig").splitlines()]
    assert len(notes)==len(traces)==60
    blind=index(dest/"blind.jsonl")
    single={(r["id"],r["side"]):r for r in read(dest/"individual.jsonl")}
    assert len(single)==120 and len(blind)==60
    graph=index(lm.root/"graph.jsonl")
    hy=index(v.out/"hybrid.jsonl")|index(work/"hybrid.jsonl")
    ranks=index(root/"ranks.jsonl")
    extra=index(work/"extra.jsonl")
    data={x["question_id"]:x for x in json.loads(lm.src.read_bytes())}
    stage=defaultdict(list)
    for t,(i,label,confidence,note) in zip(traces,notes):
        assert t["id"]==i
        n=t["n"]
        assert (n in needed)==(label=="检")
        assert t["ars_correct"]==int(n>35)
        t.update(primary=labels[label] if n<=35 else label,confidence=confidence,reason=note,blind=blind[i],
                 reassessment={side:single[i,side] for side in ("ARS","mem")},missing=[],refusal=bool(lm.refusal(t["ARS"])))
        if n not in needed:continue
        d=lm.history(data[i])
        pool=(ranks|extra)[i]["pool"]
        order=rank(t["question"],d,pool)
        for k in needed[n]:
            assert k not in t["refs"]+t["trace"]["extra"]
            g=pos(graph[i]["refs"],k)
            den=pos(hy[i]["dense"],k)
            kind="两路均漏" if not (g or den) else "融合截断" if k not in pool else "重排截断"
            stage[kind].append(n)
            t["missing"].append(dict(key=k,graph=g,dense=den,rrf=pos(pool,k),rank=pos(order,k),stage=kind,marked=k in t["marks"],source=d[k]))
    losses=traces[:35]
    wins=traces[35:]
    doc=["# v0.13 · 60 道分歧题逐题复核","",
        "沿用[全量配对实验](../comparison/v012/REPORT.md)的 500 题自动分，memo-field v0.12 ARS 448，Mem0 OSS GPT-5 抽取版 458。双方共同答对 423，均错 17。分歧题由 Mem0 独对 35、ARS 独对 25 组成。所有比例都注明分母，不代表全量错误分布。原分及两份候选快照未修改。",
        "",
        "复核原评分缓存、重排名次、原文、首答、过滤、补检、最终校验和两方输出。按最直接且可定位的原因分配一个主因，其他线索记在说明中。检索缺失要求必要信息没有送到阅读器或补检，已有等价事实时不按漏标注归因。建议题若已有偏好而未用归偏好；已提出可用回答又被撤回、或能提供部分事实仍全拒归过拒。日期窗或新旧状态归时间。可疑评分与题面错误分别列出。此为观察性归因，未强插证据重答，不能把每个案例算作可恢复分数。"]
    table(doc,"35 道 Mem0 独对题","主因|题数|占 35 题|其中 ARS 拒答|序号")
    for name in labels.values():
        group=[t for t in losses if t["primary"]==name]
        doc.append(line(name,len(group),f"{len(group)/35:.1%}",sum(t["refusal"] for t in group),"、".join(str(t["n"]) for t in group)))
    doc.extend(["","裁判项中，34 号两边只差句末标点，可确认判分不一致，但无法仅据此断言哪方应得分。1、2 号属疑似，涉及限量对象和时长精度。27 号题面珠宝与吊灯不符，单列。若只算确定的裁判不一致，占 1/35。","",
        "18 次标准拒答中，10 次缺少关键输入、3 次未利用偏好、3 次主要是过拒，余下 2 次为判分或题面争议。35 题中只有 9 号被最终 S 拦下，该题又缺第二本杂志。放宽所有拒答可能重现本科项目与论文会议混淆（22 号）。",
        "",
        "20 题首轮标注不齐。4 号和 11 号有足够替代信息，28 号补检命中。32 号标注齐全却缺未标注的出生日期。综合归入检索缺失 18 题。"])
    table(doc,"关键缺失发言追踪","阶段|缺失条数|涉及题数|序号")
    for k,z in stage.items():doc.append(line(k,len(z),len(set(z)),"、".join(map(str,sorted(set(z))))))
    doc.append("\n逐条按首次丢失阶段计算，同题可以跨阶段。8 号免费活动不计入缺失金额，32 号补记未标注原话。")
    table(doc,"仅改变保留深度可补齐的必要发言","统一读取上限|18 题中可补齐的题数|序号")
    for depth2 in (20,25,30,35,50):
        count=[n for n in needed if all((z["rank"] or 999)<=depth2 for z in losses[n-1]["missing"])]
        doc.append(line(depth2,len(count),"、".join(map(str,count))))
    table(doc,"全量题型的胜负分解","题型（含无答案）|ARS 独对|Mem0 独对|ARS 净胜")
    for c in dict.fromkeys(x["question_type"] for x in data.values()):
        a,b=[sum(data[t["id"]]["question_type"]==c for t in g) for g in [wins,losses]]
        doc.append(line(names[c],a,b,a-b))
    doc.extend(["","25 道 ARS 独对题中，Mem0 输出可见 5 次拒答、4 次漏项、5 次范围差异、3 次时间差异、3 次状态更新差异、1 次清单定位错误、1 次空输出，以及 3 道需单列的评分或前提争议。Mem0 只提供公开答案，无法确定其内部检索和过滤根因。"])
    table(doc,"两次附加检查","检查|结果")
    same=sum(t["blind"]["forward"]==t["blind"]["reverse"] for t in traces)
    doc.append(line("GLM-5.3 Flash 匿名双答换序",f"还原顺序后 {same}/60 判定一致，30 题始终只给第一份答案通过。位置偏差明显，弃用投票。"))
    for group,title in [(losses,"Mem0 独对的 35 题"),(wins,"ARS 独对的 25 题")]:
        c=Counter((t["reassessment"]["ARS"]["label"],t["reassessment"]["mem"]["label"]) for t in group)
        doc.append(line("Qwen 单答案复评 · "+title,"、".join(f"{a}/{b} {n}" for (a,b),n in c.items())))
    doc.extend(["","单答案按 ARS / Mem0 展示。逐条独立请求，隐藏来源、对手和原分，提供题目、参考、标注摘录及一份回答。单答案模型与 ARS 回答器同源，GLM 换序不稳，标注摘录也可能不完整，两项只作辅助。Mem0 原 GPT-5 裁判在 1、25 号给 Mem0 未通过，统一裁判改为通过。","",
        "## 优先级","","1. 先补齐检索。10 道时间失分中 8 道缺必要发言，另 1 道过拒、1 道题面冲突。跨会话 13 道失分中 9 道检索缺失。遇到缺少比较项、列表不完整或同会话缺日期时，在原预算之外按需补读至第 30 名或目标会话的邻近原话。对两路漏召和融合丢失分别试人物属性、日期子查询和单路补回。跟踪补齐与正确翻转，避免扩大干扰。","2. 偏好任务单独走建议阅读路径，先提取用户约束，再生成可执行建议。没有记录具体推荐时允许条件式建议，不能捏造事实。6 题中 4 题主因为偏好推理，另 1 题检索、1 题过拒。","3. 保留首答与证据，复查重读及 notes 撤回答案。先核对 6、14、28、35 号。增加语义等价、标点和时间粒度审查，隔离 1、2、27、34、38 号争议。","4. 回归原 500 题，单列 25 道原优势、30 道负样本和其余题目。单独准备未用于调参的验证集。","",
        "[完整证据与处理轨迹](cases.jsonl) · [换序复判](blind.jsonl) · [单答案复判](individual.jsonl)"])
    table(doc,"单答案复核未复现原胜负的题目","序号|题号|ARS 复判|Mem0 复判|判断依据或局限")
    for t in traces:
        a,b=[t["reassessment"][side]["label"] for side in ("ARS","mem")]
        if (a,b)==(("PASS","FAIL") if t["ars_correct"] else ("FAIL","PASS")):continue
        doc.append(line(t["n"],t["id"],a,b,t["reason"]))
    doc.extend(["","49 道复现原胜负。上述 11 道中，复判时模型只看到标注摘录，未必看到未标注的补充事实。例如 4 号遗漏产品发布团队，32 号遗漏出生日期。不能把复判差异都算成裁判错误。","","## 复现方式","","在 memo-field 目录执行下列命令，默认仅使用原始语料和请求缓存。notes.txt 为人工逐题编码，报告脚本按题号核对并汇总。","",chr(96)*3+"powershell","python -X utf8 review_v013.py","python -X utf8 blind_v013.py","python -X utf8 single_v013.py","python -X utf8 report_v013.py",chr(96)*3])
    for group,title in [(losses,"35 道失分题"),(wins,"25 道反向分歧")]:
        table(doc,title,"序号|题号|问题|主因或输出差异|置信|首轮标注命中|ARS 答案摘要|Mem0 答案摘要|依据")
        for t in group:
            doc.append(line(t["n"],t["id"],t["question"],t["primary"],t["confidence"],str(len(set(t["marks"])&set(t["refs"])))+"/"+str(len(t["marks"])) if t["marks"] else "—",t["ARS"][:74],t["mem"][:74] or "空",t["reason"]))
    (dest/"cases.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in traces),encoding="utf8")
    (dest/"REPORT.md").write_text("\n".join(doc)+"\n",encoding="utf8")
    files=list(dest.glob("*.jsonl"))+[dest/"REPORT.md",dest/"notes.txt",work/"manifest.json"]+list(Path(".").glob("*v013.py"))
    (dest/"manifest.json").write_text(json.dumps({p.as_posix():sha(p) for p in files},indent=2))
if __name__=="__main__":build()
