from freeze_hybrid import *
from report_lme import names
from error_cases import marked
import hybrid_v011 as hy

review={
"7024f17c":("时间口径","5 月 30 日问上周，30 分钟跑步出现在 5 月 20 日，早于上一自然周。未见上周瑜伽时长，参考 0.5 与时间窗不符，答 0 也缺乏充分依据。"),
"3a704032":("时间口径","5 月 20 日说两周前买两盆，25 日说上月获赠一盆。按上个自然月为 1，参考 3 混用了上月与近一个月。"),
"9aaed6a3":("时间口径","5 月 23 日说上周四消费 75 美元，指 18 日。5 月 30 日提问的上周四为 25 日。按 1% 可算 0.75，但交易日不匹配。"),
"370a8ff4":("时间口径","1 月 19 日至 4 月 10 日相隔 81 天，即 11 周 4 天。首次回答吻合，参考 15 周无日期支持。"),
"0a995998":("标注或前提","两段均说 2 月 5 日在 Zara 买靴、换码后待取，疑似重复叙述。加上西装为 2，参考 3 的计件口径不明。"),
"37f165cf":("标注或前提","440 与 416 页合计 856，但两条均在 5 月说刚读完，未建立题中 1 月与 3 月对应关系。"),
"71017277":("标注或前提","上周六姨妈送的是水晶吊灯，题目问珠宝。亲属与参考相符，物品前提不符。"),
"7405e8b1":("标注或前提","HelloFresh 首单 40%，UberEats 上周订单 20%，后者未说明是首单。候选 Yes 后被核验拒答，不能仅按评分认作误拦截。"),
"830ce83f":("状态更新","5 月 24 日芝加哥，27 日搬回郊区。过滤仍保留两地，回答停在旧状态。"),
"852ce960":("状态更新","8 月预批 35 万，11 月回顾预批 40 万。按更新题取后者，模型选了旧数。两条未直接说明是否同一笔。"),
"07741c45":("状态更新","5 月 25 日床下，29 日衣柜鞋架。首答已选床下，过滤又删除了新位置，阻断纠正机会。"),
"9ee3ecd6":("计算或聚合","还需积分应为 300 门槛减去已有 200。首答直接给门槛，过滤又删掉余额。"),
"4f54b7c9":("计算或聚合","古董两组各 2、3 件。首答 5 正确，竞争检测触发过滤后两条仍在，第二次阅读改成 2。可确定退步发生在重读。"),
"gpt4_fe651585":("未标注上下文","Rachel 的双胞胎出生于 2 月 12 日见 D46:0，未标注，向量第 7、融合第 24，未进前 10。标注只说双胞胎在长大，无法与 Alex 1 月收养比较。"),
"22d2cb42":("事件归属","D24:4 确认在 Main St 音乐店维修。D10:10 仅说朋友推荐 Rhythm Central，模型把候选店当作已使用的店。地点部分吻合，店名缺依据。")}
negnotes={
"88432d0a_abs":"缺少烤蛋挞记录，答 0 将未知等同于零，原裁判放行。",
"6456829e_abs":"番茄 5 棵有依据，明确说明辣椒信息缺失，部分作答合格。",
"a96c20ee_abs":"论文海报、哈佛研究会议与本科课程项目混淆。RC2 拒答，混合新增误答。",
"09ba9854_abs":"出租车与火车价格无法推出公交差价。两组均答 40 至 50 美元。"}
def line(*xs):return "|"+"|".join(str(x).replace("|","/").replace("\n"," ") for x in xs)+"|"
def table(lines,title,cols):
    lines.extend(["","## "+title,"","|"+cols+"|","|"+"---|"*(cols.count("|")+1)])
def run():
    validate()
    rows=read(audit/"ranks.jsonl")
    neg=read(audit/"negative.jsonl")
    assert len(set(r["id"] for r in neg))==len(neg)==30
    assert {r["id"] for r in rows}=={r["id"] for r in read(out/"answers_hybrid.jsonl") if not r["correct"]} and len(rows)==50
    partial=[r for r in rows if any(z["stage"]!="hit" for z in r["marks"])]
    full={r["id"]:r for r in rows if r not in partial}
    assert full.keys()==review.keys()
    assert {r["id"] for r in neg if not lm.refusal(r["answer"])}==negnotes.keys()
    lines=["# v0.11 混合检索冻结后复核","","[冻结清单](../hybrid_frozen/sha256.json)覆盖源码、数据指纹、原排名和评分。原 320 题答对 270，维持 84.38%。本次未改动计分。发言按 has_answer 标记，长发言以首块代表。下述损失以首轮检索为准，不能直接归因为最终答错。","",
    "35 题含跨会话 22、时间推理 13。向量前 50 漏 20 条，Graph 找回其中 8 条。两路共同漏召 12 条，RRF 前 30 再丢 19 条，重排前 10 再丢 28 条。共缺 59 条。19 条融合损失中，14 条为向量独有，5 条为 Graph 独有。过滤又移除 2 条已命中发言，补检列表出现 2 条重排漏掉的发言，均未答对。"]
    table(lines,"35 题各阶段","阶段|命中发言 / 121|齐全题 / 35|本阶段损失发言|涉及题数（可重叠）|首次不齐题数")
    m=[z for r in partial for z in r["marks"]]
    assert len(m)==121
    prev=35
    for title,key,stage in [("Graph 50","graph",None),("向量 50","dense",None),("并集","fusion","miss"),("RRF 30","rank","rrf"),("重排 10","hit","cut")]:
        def hit(z):return z["stage"]=="hit" if key=="hit" else bool(z[key])
        n=sum(all(hit(z) for z in r["marks"]) for r in partial)
        loss=[sum(z["stage"]==stage for z in m),sum(any(z["stage"]==stage for z in r["marks"]) for r in partial),prev-n] if stage else ["—"]*3
        lines.append(line(title,sum(map(hit,m)),n,*loss))
        if stage:prev=n
    lines.extend(["","7 题在多个阶段丢失发言。首次不齐按并集、融合、重排依次归类，每题只记一次。两路共同漏掉的 12 条向量名次为 "+ "、".join(map(str,sorted(z["dense_rank"] for z in m if z["stage"]=="miss")))+"。向量取到 100 可额外召回其中 8 条，还要经过融合和重排。"])
    data,graph=inputs()
    hyrows=read(out/"hybrid.jsonl")
    ranks={}
    for h in hyrows:
        i=h["id"]
        x=data[i]
        d=lm.history(x)
        res=hy.call("rerank",model=hy.RANK,query=x["question"],documents=[d[k]["text"][:1600] for k in h["pool"]],top_n=len(h["pool"]))
        order=[h["pool"][v["index"]] for v in sorted(res["results"],key=lambda v:-v["relevance_score"])]
        assert order[:10]==h["refs"]
        ranks[i]=max((order.index(k)+1 if k in order else 999) for k in marked(x))
    table(lines,"固定原重排顺序，仅离线调整截断","读取条数|35 题中命中发言|35 题中新齐全|320 题中齐全")
    for n in (10,12,15,20,25,30):
        lines.append(line(n,sum((z['rank'] or 999)<=n for z in m),sum(ranks[r["id"]]<=n for r in partial),sum(k<=n for k in ranks.values())))
    lines.extend(["","此处未重新调用阅读器，不代表能多答对相同数量。"])
    table(lines,"证据不齐逐题记录","题号|问题|参考|回答|标注数|缺失发言及 Graph / 向量 / 融合 / 重排名次")
    for r in partial:
        loss=[]
        for z in r["marks"]:
            if z["stage"]=="hit":continue
            loss.append(z["ref"]+" "+" / ".join(str(z[k] or "—") for k in ("graph","dense_rank","fusion","rank")))
        lines.append(line(r["id"],r["question"],r["gold"],r["answer"],len(r["marks"]),"；".join(loss)))
    lines.extend(["","Graph 名次仅在前 50 可见，向量名次由原向量缓存全量重算。融合与重排名次来自原排序，— 表示未入相应候选。"])
    table(lines,"标注齐全仍答错的 15 题","题号|主因|问题|参考|首答|最终|复核依据")
    for i,(reason,note) in review.items():
        r=full[i]
        lines.append(line(i,reason,r["question"],r["gold"],r["first"],r["answer"],note))
    lines.extend(["","主因按题互斥，时间口径与标注或前提合计 8 题为疑似冲突，未重新判分。3 题过滤列表删掉了标注，均在过滤前已经答错。古董题的退步发生于过滤后重读，标注本身仍在。"])
    table(lines,"30 道无答案题","组别|标准拒答|原裁判通过|人工认可拒答或有边界的部分回答|人工误答率")
    for a,b,c in [("RC2","rc2","rc2_correct"),("混合","answer","correct")]:
        strict=sum(lm.refusal(r[b]) for r in neg)
        ok=sum(r[c] for r in neg)
        manual=strict+1
        lines.append(line(a,f"{strict}/30",f"{ok}/30",f"{manual}/30",f"{(30-manual)/30:.2%}"))
    lines.extend(["","RC2 的两条非标准回答和混合的四条均逐题检查。两组均只认可番茄题的部分回答。混合较 RC2 多错 2 题，样本量小，不外推总体。"])
    table(lines,"无答案明细","题号|问题|RC2|混合|混合裁判通过|复核")
    for r in neg:lines.append(line(r["id"],r["question"],r["rc2"],r["answer"],r["correct"],negnotes.get(r["id"],"标准拒答")))
    lines.extend(["","## 下一轮建议","","1. 在冻结版本上隔离测试重排前 15、前 20 和按需扩展。优先处理计数、排序与时间比较，保留前 10 作对照。同步校验事件对象、计数零值依据与未给出的比较项，回归 320+30 题。","2. [融合候选模拟](pools.md)显示，固定向量 50，RRF 30 扩至 50 可使 320 题中重排前齐全数从 291 增至 298。向量单独扩至 100，固定 RRF 30 反而降至 282，双路命中加分可能挤掉其他候选。优先测 RRF 50 和两路独有候选保留，固定阅读前 10。","3. 阅读侧保留首次答案并核对重读差异，更新题比较新旧时间，聚合题检查运算字段。对 8 道疑似冲突独立盲审，在确认前保留原分。","","[逐发言完整追踪](ranks.jsonl) · [无答案结果](negative.jsonl) · [无答案检索](hybrid.jsonl)","","离线复核依次运行 freeze_hybrid.py、negative_hybrid.py --verify、stages_hybrid.py、dense_audit.py、pool_audit.py、report_hybrid_audit.py。依赖原数据与本地请求缓存。"])
    (audit/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    validate()
if __name__=="__main__":run()
