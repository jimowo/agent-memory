"""Aggregate paired LongMemEval-S outputs. No oracle fields enter the reader."""
from ablate_v013 import *
from report_lme import names,exact
from mem0_v012 import external
from error_cases import marked
from statistics import mean

order=["AS","B","Mem0","C","F","T","P","FT","FP","TP","FTP"]
def line(*args):return "|"+"|".join(str(a).replace("|","/").replace("\n"," ") for a in args)+"|"
def table(lines,title,header):
    lines.extend(["","## "+title,"","|"+header+"|","|"+"---|"*(header.count("|")+1)])
def paired():
    data,base,scores=inputs()
    plans=index(dest/"plans.jsonl")
    rows=index(dest/"results.jsonl")
    cases=index(dest.parent/"cases.jsonl")
    as_preds={r["question_id"]:r["hypothesis"] for r in read(work/"AS.jsonl")}
    mem=external(data)["gpt5"]
    assert plans.keys()==rows.keys()==scores.keys()==data.keys()
    manual={(z['id'],z['answer']):z for z in read(dest/"manual.jsonl")}
    used=set()
    result=[]
    for i,x in data.items():
        row=rows[i]
        assert set(row["answers"])==set(order)-{"AS","Mem0"}
        assert row["answers"]["B"]==base[i][2] and row["correct"]["B"]==scores[i]["score"]["ARS"]
        ab=i.endswith("_abs")
        c=cases.get(i)
        group="rest" if c is None else "win" if c["ars_correct"] else "loss"
        assert (c is None)==(scores[i]["score"]["ARS"]==scores[i]["score"]["gpt5"])
        refs=base[i][1]
        out=dict(id=i,category=x["question_type"],ab=ab,question=x["question"],target=x["answer"],group=group,
                 number=c["n"] if c else None,cause=c["primary"] if c else "",triggers=plans[i]["reasons"])
        gold=set(marked(x)) if not ab else set()
        for a in order:
            if a in ("AS","Mem0"):
                p=as_preds[i] if a=="AS" else mem[i][0]
                score=scores[i]["score"]["AS" if a=="AS" else "gpt5"]
                ev=None
            else:
                p=row["answers"][a]
                score=row["correct"][a]
                ev=row["traces"][row["group"][a]]["refs"] if a in row["group"] else refs
            review=score
            if ab:
                if lm.refusal(p):review=1
                else:
                    review=manual[i,p]["ok"]
                    used.add((i,p))
            out[a]=dict(answer=p,score=score,review=review,refusal=int(lm.refusal(p)),
                 full=int(gold<=set(ev)) if ev and gold else None,k=len(ev) if ev else None,
                 found=all(z["key"] in ev for z in c["missing"]) if c and c["missing"] and ev else None)
        result.append(out)
    assert used==manual.keys()
    return result

def pair(g,a,b):
    return [sum(r[a]["score"]-r[b]["score"]==n for r in g) for n in (1,-1)]
def total(g,a,key="score"):return sum(r[a][key] for r in g)
def pct(g,a):return f"{total(g,a)/len(g):.2%}"
def build():
    rs=paired()
    with (dest/"paired.jsonl").open("w",encoding="utf8") as f:
        for r in rs:print(json.dumps(r,ensure_ascii=False),file=f)
    pos=[r for r in rs if not r["ab"]]
    neg=[r for r in rs if r["ab"]]
    loss,win,rest=[[r for r in rs if r["group"]==key] for key in ["loss","win","rest"]]
    miss=[r for r in loss if r["B"]["found"] is not None]
    assert [len(g) for g in (pos,neg,loss,win,rest,miss)]==[470,30,35,25,440,18]
    assert [total(rs,a) for a in ["AS","B","Mem0"]]==[446,448,458]
    lines=["# v0.13 · LongMemEval-S 500 题配对消融","",
      "B 为冻结的 v0.12 ARS，AS 为另一冻结候选。Mem0 为 GPT-5 抽取版的公开回答，沿用[上轮同裁判重评](../../comparison/v012/REPORT.md)。未重跑 Mem0 的存储与检索。总分是全 500 题的自动评分，另列 470 题可答准确率与 30 题负样本误答率。负样本复核只判断是否编造被问的缺失信息，允许有依据的部分回答。目标按同一方案总分至少 460/500、复核误答最多 1/30 判断。","",
      "- F 缺失事实补检。对满足路由条件的题，按问题日期提取相对时间线索，扫描该题未读的用户发言。长发言取首尾合计 480 字符，每批约 6 万字符，模型选出补充发言，再合并日期命中，最多 16 条。若没有补充内容，单独的 F 保留原答案。",
      "- T 自适应二读。拒答、聚合或比较、部分高风险路径及建议类问题从原重排次序取前 30。与 F 叠加时先取前 30 再去重合并补检，因此总数可超过 30。原文按角色和任务截长。",
      "- P 偏好阅读。按建议类问法路由，读取用户实际约束，允许提出有依据的新建议。输出须引用有效的用户发言 ID。没有命中建议路由时不生效。未向生成模型提供题型、题号、分组或答案。",
      "- 事实二读共享提示词。默认保留旧答，改答要求有效出处，并用同一 Qwen 模型单独核对；零值还须引用用户原话。偏好组不做事实纠错审批。旧有 S 校验在冻结首答上保留，后续二读可以恢复拒答。C 单独用原候选发言重读，检查二读流程本身的影响。",
      "",
      "原始 Graph、Embedding 和重排沿用 v0.12 的缓存。新增回答使用 CloseRouter cannbot-qwen3.8-flash，评分使用 deepseek-v4-flash 和原确定性拒答规则。同一题同一回答复用判定。未触发的路径按原回答计分，所有组分母均为 500。本轮按同一批题的错误设计，属于回归实验，不能外推到未见数据。"]
    lines.extend(["","## 结论与风险","","FTP 在 500 题上由 448 提升到 466，超过 460 题目标。负样本仍有 1 道误答，处在最多允许 1 道的边界。与 Mem0 相比，FTP 独对 24，Mem0 独对 16，双侧 p=0.2682。不同回答模型、复用开发题与多组比较均限制跨系统结论。Mem0 的自由文本拒答与内部固定拒答标记不可直接对照，省略其可答题拒答和误答拆分。","",
        "35 道原失分恢复 21，原优势退步 2，其余 440 道新增正确 1、损失 2。净增集中在已复核的开发题。建议保留 FTP 作为最高分实验候选，同时保留 FP 做对照。FP 只少 2 分，偏好全对、原优势只损失 1 题。两者都需要全历史扫描，不能用二读条数代表总成本。","",
        "共 276 题进入事实补检路由，85 题返回非空补充，30 题命中建议路由。跨组合去重后的 10 次事实二读未通过格式或出处校验，按设计回退。FTP 中有 3 次，分别为毕业年龄差、蓝草乐队和工程师岗位负例。前两题的正文有参考所需信息，但引用头出现提示词示例式编号。后续宜用动态编号和结构化校验重试，不能简单跳过引用检查。最后一题的拟议答案存在岗位替换风险。","",
        "FTP 唯一负样本误答为 a96c20ee_abs，沿用 ARS 的 Harvard University。未触发本轮补检，仍然混淆论文海报会议和本科课程项目。每题约占负样本 3.33 个百分点。Mem0 的 0 次蛋挞回答在原自动分中通过，复核视为无依据。","",
        "## FTP 的四道退步","","- 88432d0a（原优势 36）。烘焙次数由 4 改为 5。二读增加苹果派、饼干等事件，涉及未精确注明日期的相对时间。F、T 单开均未失分，合并后退步。","- d851d5ba（原优势 39）。募款从 3750 改成 8750 美元，新增证据为参与组织的音乐义演筹得超过 5000 美元。活动总额和个人筹款口径需区分，参考也有近似，暂沿用原判。","- 46a3abf7（其余题）。鱼缸数从 3 改为 2。原证据重读也退步，需要核对旧缸是否仍在持有。","- 9d25d4e0（其余题）。珠宝数量由 3 改成 4。补检引入祖传吊坠评估记录，提及或估价不能证明在指定时间内获得。","",
        "其余 440 题中唯一新增正确是 6e984302，补回比赛所购雕塑工具。下一轮应优先核对聚合范围与新增事件的时间、主体和获得状态，使用独立样本检验后再切换默认版本。"])
    table(lines,"整体结果","组|答对 / 500|准确率|可答题正确 / 470|可答准确率|可答拒答|可答误答|负例自动误答|负例复核误答|复核误答率|复核后总分|达标")
    for a in order:
        bad=30-total(neg,a,"review")
        ok=total(rs,a)>=460 and bad<=1
        lines.append(line(a,total(rs,a),pct(rs,a),total(pos,a),pct(pos,a),total(pos,a,"refusal") if a!="Mem0" else "—",470-total(pos,a)-total(pos,a,"refusal") if a!="Mem0" else "—",30-total(neg,a),bad,f"{bad/30:.2%}",total(rs,a,"review"),"是" if ok else "否"))
    table(lines,"相对 ARS 的原始分组变化","组|恢复 / 35|退步 / 25|其余 440 新增正确|其余 440 损失正确|其余正确 / 440|总净增|改答题数")
    for a in order:
        w,l=pair(rest,a,"B")
        lines.append(line(a,total(loss,a),25-total(win,a),w,l,total(rest,a),total(rs,a)-448,sum(r[a]["answer"]!=r["B"]["answer"] for r in rs)))
    lines.append("\n35/25/440 依据上次自动计分固定，分别含 "+"/".join(str(sum(r["ab"] for r in g)) for g in (loss,win,rest))+" 道无答案题。440 题原基线正确 423，错误 17。")
    cats=list(dict.fromkeys(r["category"] for r in rs))
    groups=[[r for r in rs if r["category"]==c] for c in cats]
    table(lines,"各题型正确数（含无答案）","组|"+"|".join(names[c]+" / "+str(len(g)) for c,g in zip(cats,groups)))
    for a in order:lines.append(line(a,*[total(g,a) for g in groups]))
    table(lines,"配对增益及逐项去除","对照|方案|新增正确|损失正确|净增|双侧精确 McNemar p")
    for b,a in [("B",x) for x in order[3:]]+[("C","T"),("TP","FTP"),("FP","FTP"),("FT","FTP"),("AS","FTP"),("Mem0","FTP")]:
        w,l=pair(rs,a,b)
        lines.append(line(b,a,w,l,w-l,f"{exact(w,l):.4g}"))
    lines.append("\np 值未做多重比较校正。观察到的开关收益包含交互，不能直接相加。")
    table(lines,"35 题按复核主因看恢复数","主因|题数|C|F|T|P|FT|FP|TP|FTP")
    for c in dict.fromkeys(r["cause"] for r in sorted(loss,key=lambda z:z["number"])):
        g=[r for r in loss if r["cause"]==c]
        lines.append(line(c,len(g),*[total(g,a) for a in order[3:]]))
    table(lines,"证据是否转化为得分","组|首轮或二读输入平均条数|470 题标注齐全|18 题缺失项补齐|其中答对|未补齐仍答对")
    for a in order[3:]:
        g=[r for r in miss if r[a]["found"]]
        lines.append(line(a,f"{mean(r[a]['k'] for r in rs):.2f}",total(pos,a,"full"),len(g),total(g,a),total(miss,a)-total(g,a)))
    lines.append("\n标注按原发言首块编号计。18 题使用上一轮事后核定的必要发言，包括 1 条未标注原话。命中只表示证据编号入选。")
    table(lines,"FTP 逐题记录，含全部分歧及其他翻转","序号|题号|原组|问题|ARS|FTP|正确性|原主因或差异")
    for r in sorted(rs,key=lambda r:r["number"] or 999):
        if r["number"] or r["FTP"]["score"]!=r["B"]["score"]:
            lines.append(line(r["number"] or "—",r["id"],r["group"],r["question"],r["B"]["answer"][:76],r["FTP"]["answer"][:100],str(r["B"]["score"])+" → "+str(r["FTP"]["score"]),r["cause"]))
    table(lines,"负例复核（未列出的标准拒答直接通过）","题号|回答摘要|出现组|复核通过|依据")
    for m in read(dest/"manual.jsonl"):
        r=next(r for r in neg if r["id"]==m["id"])
        lines.append(line(m["id"],m["answer"][:85]," ".join(a for a in order if r[a]["answer"]==m["answer"]),m["ok"],m["note"]))
    table(lines,"新增请求日志","阶段|返回模型名|成功请求|输入 tokens|输出 tokens")
    for phase,path in [("补检",dest/"usage.jsonl"),("回答核验及评分",dest/"qa/usage.jsonl")]:
        calls=read(path)
        for m in sorted({r[0] for r in calls}):
            part=[r for r in calls if r[0]==m]
            lines.append(line(phase,m,len(part),sum(r[1] for r in part),sum(r[2] for r in part)))
    lines.extend(["","包含全部消融及对照共享的新请求，不是单方案部署成本，未重复计入缓存命中。","",
       "[逐题评测](paired.jsonl) · [补检轨迹](plans.jsonl) · [回答与引用](results.jsonl) · [哈希清单](manifest.json)","",
       "离线复现需保留原始数据和请求缓存，依次执行以下命令。生成新结果时前两条的 --verify 改为 --execute。","",
       chr(96)*3+"powershell","python -X utf8 recall_v013.py --verify","python -X utf8 ablate_v013.py --verify","python -X utf8 ablation_report_v013.py","python -X utf8 -m unittest -q",chr(96)*3])
    (dest/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    files=[dest.parent/"manifest.json",dest/"REPORT.md",*dest.rglob("*.jsonl"),*[Path(s+"_v013.py") for s in ["recall","ablate","ablation_report","test"]]]
    (dest/"manifest.json").write_text(json.dumps({p.as_posix():sha(p) for p in files},indent=2))
if __name__=="__main__":build()
