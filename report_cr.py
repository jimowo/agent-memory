from collections import Counter
import json
from math import comb

def finish(sets,root,arms):
    assert [len(sets[k]) for k in ("positive","negative","time","other")]==[1533,446,320,1213]
    assert len({x["id"] for k in ("positive","negative") for x in sets[k]})==1979
    lines=["# CloseRouter 全量回归","",
    "可回答题使用 Rerank 前五，负样本使用 Graph 前五。Qwen3.8 Flash 重新生成答案与笔记，DeepSeek V4 Flash 负责核验及规则未决时的评分。候选只评分一次，核验看不到参考答案。同一模型用于核验和判分，存在相关偏差。","",
    "v09 只对恢复的候选核验。all 核验全部实质候选，B 增加事实笔记，AB 再按人物分组。各组只接受候选或拒答。变化与 v09 配对，负样本所有实质回答计错。",""]
    for k,label in [("positive","可回答"),("time","时间"),("other","非时间"),("negative","无答案")]:
        rows=sets[k]
        n=len(rows)
        lines.extend([f"## {label}（{n}）","","|组|正确|准确率|误答|误答率|拒答率|作答准确率|对转拒|错转拒|拒转对|拒转错|配对 p|",
                      "|---|"+"---:|"*11])
        for a in arms:
            t=Counter(r["scores"]["v09"]+r["scores"][a] for r in rows)
            c,w,h=[sum(r["scores"][a]==v for r in rows) for v in "CWR"]
            assert c+w+h==n and not t["CW"] and not t["WC"]
            x,y=(t["WR"],t["RW"]) if k=="negative" else (t["CR"],t["RC"])
            p=min(1,2*sum(comb(x+y,z) for z in range(min(x,y)+1))/2**(x+y))
            vals=[a,c,"—" if k=="negative" else f"{c/n:.2%}",w,f"{w/n:.2%}",f"{h/n:.2%}",
                f"{c/(c+w):.2%}" if k!="negative" and c+w else "—",t["CR"],t["WR"],t["RC"],t["RW"],f"{p:.3g}"]
            lines.append("|"+"|".join(map(str,vals))+"|")
        lines.append("")
    lines+=["双侧精确 McNemar 检验对可回答题比较正确率，对负样本比较误答率。未做多重比较校正，未预设非劣界值，无显著差异不能证明准确率相同。",""]
    for a in arms[1:]:
        delta=lambda name,v:sum(int(r["scores"][a]==v)-int(r["scores"]["v09"]==v) for r in sets[name])
        lines.append(f"- {a} 相对 v09 答对数变化 {delta('positive','C'):+d}，可回答题误答数变化 {delta('positive','W'):+d}，负样本误答数变化 {delta('negative','W'):+d}。")
    with (root/"changes.jsonl").open("w",encoding="utf8") as f:
        for r in sets["positive"]+sets["negative"]:
            if len(set(r["scores"].values()))>1:print(json.dumps(r,ensure_ascii=False),file=f)
    (root/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
