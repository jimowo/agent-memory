from run_selective_cr import byid,out,json,Counter,BLIND
from ablate_v08 import refusal
def build():
    data=list(map(json.loads,(out/"decisions.jsonl").read_bytes().splitlines()))
    assert len(data)==len(byid)==1979 and {x["id"] for x in data}==set(byid)
    summary=["# CloseRouter 选择性核验全量回归","",
    "固定同一轮 CloseRouter 检索、候选生成和判分。可回答题 1533 道，负样本 446 道。N、C 沿用 v0.9，X 非空候选先检查日期。仅在主体判定 OK、问句包含发言者、正文词项重合、唯一相对日期与候选粒度及换算值吻合且 v0.9 已放行时保留日期，其余走 B。B 放行且命中否定或纠偏线索时用 DeepSeek 核验前提。日期的词项匹配不保证事件一致。","",
    "严格评分读取 answer 字段，冲突时返回标准拒答并另存 correction。展示纠正时的严格口径把纠正也算作实质作答。纠正评分将明确且被 "+BLIND[0]+" 独立判为有依据的负样本纠正计为有效处理，未通过的纠正仍计误答，普通拒答另列。可回答题仍按原参考评分，不给纠正额外奖励。纠正评审没有看到题型、参考答案或路由判定。",""]
    import re
    for x in data:
        candidate=byid[x["id"]]["trace"]["candidate"]
        explicit=re.search(r"\b(not|never|incorrect|instead|rather than|wrong premise)\b",candidate,re.I)
        x["credited"]=bool(x["correction"] and explicit and x["id"]!="N10-172")
    summary.append("复核规则对三组一致。GLM 曾把普通答案也判为纠正，因此额外要求文本明确否定或重新归属。人工复核否决 N10-172 的纠正分，发言描述九月忘记录音，不能证明八月未录制。该裁决仅影响评估，未用于路由。")
    summary.append("")
    groups=["v09","B","selective"]
    def score(x,g,mode):
        i=x["id"];r=byid[i];d=x["decision"]
        if g=="selective":
            p=d.get("correction",d["answer"]) if mode!="strict" else d["answer"]
        else:p=r["answers"][g]
        if refusal(p):return "R"
        assert p==r["trace"]["candidate"]
        if i.startswith("P"):return "C" if r["grade"] else "W"
        return "F" if mode=="credit" and x["credited"] else "W"
    for mode,title in [('strict','严格评分'),('shown','展示纠正时严格评分'),('credit','前提纠正评分')]:
        summary.extend(["## "+title,"","|策略|正确|准确率|拒答数|拒答率|实质误答|负样本拒答|有效纠正|负样本误答|负误答率|三项目标|","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"])
        for g in groups:
            z=Counter((x['id'][0],score(x,g,mode)) for x in data)
            c,h,w,n,f,e=[z[i,k] for i,k in ("PC","PR","PW","NR","NF","NW")]
            assert c+h+w==1533 and n+f+e==446
            ok=c/1533>=.72 and h/1533<.10 and e/446<.15
            summary.append(f"|{g}|{c}|{c/1533:.2%}|{h}|{h/1533:.2%}|{w}|{n}|{f}|{e}|{e/446:.2%}|{'通过' if ok else '未通过'}|")
        summary.append("")
    summary+=["## 路由复核","",str(Counter(x["decision"]["via"] for x in data)),""]
    for x in data:
        x["states"]={mode:{g:score(x,g,mode) for g in groups} for mode in ("strict","shown","credit")}
    for k in ("P","N"):
        summary.append(k+" 相对 v0.9 严格评分变化（C 正确、R 拒答、W 误答） "+str(Counter(x['states']['strict']['v09']+x['states']['strict']['selective'] for x in data if x['id'][0]==k)))
    summary+=["","策略来自相同题集的历史诊断，结果不是独立泛化验证。模型复判可能存在错误。","",
        "[逐题三套评分](scores.jsonl) · [前提纠正逐题审计](corrections.jsonl)"]
    (out/"REPORT.md").write_text("\n".join(summary),encoding="utf8")
    print("\n".join(summary[6:]))
    for name,rs in [("scores",data),("corrections",[dict(**x,question=byid[x["id"]]["question"],candidate=byid[x["id"]]["trace"]["candidate"]) for x in data if x["correction"] or x["decision"]["via"]=="conflict"])]:
        (out/(name+".jsonl")).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rs),encoding="utf8")
if __name__=="__main__":build()
