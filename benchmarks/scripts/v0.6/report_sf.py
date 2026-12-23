"""Summarize paired runs after full_sf.py finishes."""
from full_sf import root, price, ledger
from pathlib import Path
from statistics import mean
from hashlib import sha256
import json

rows = []
costs = {}
timing = {}
for i in range(10):
    a,b = [json.loads((root/f"{i}-{j}.json").read_bytes()) for j in range(2)]
    assert a["sample_sha256"] == b["sample_sha256"]
    for run in (a,b):
        for stage,stats in run["stages"].items():
            name = "graph_rerank" if run is b else stage
            timing.setdefault(name, []).append(stats)
            assert not stats["missing"]
            costs[name] = costs.get(name,0)+stats["tokens"]
    for x,y in zip(a["rows"],b["rows"],strict=True):
        assert all(x[k]==y[k] for k in ("question","category","gold","Graph"))
        rows.append(dict(x,conversation=i+1,Graph30=y["Graph30"],GraphRerank=y["GraphRerank"]))
assert len(rows)==1533
lines = ["# v0.6 · LoCoMo 全量检索评测", "",
         f"10 组独立对话，{len(rows)} 道有效题，失败 0 题。多跳题采用类别 1。", "",
         "|方法|Hit@1|Hit@5|Hit@10|Recall@5|多跳全部命中@5|候选 Hit@30|",
         "|---|---:|---:|---:|---:|---:|---:|"]
def recall(r,m):
    return len(set(r["gold"]).intersection(r[m][:5]))/len(r["gold"])
for m in ("Graph","Dense","RRF","GraphRerank","Rerank"):
    pool = "Graph30" if m.startswith("Graph") else m
    metrics = [mean(bool(set(r["gold"]).intersection(r[m][:k])) for r in rows) for k in (1,5,10)]
    metrics += [mean(recall(r,m) for r in rows),
                mean(recall(r,m)==1 for r in rows if r["category"]==1),
                mean(bool(set(r["gold"]).intersection(r[pool])) for r in rows)]
    name = {"GraphRerank":"Graph + Reranker","Rerank":"RRF + Reranker"}.get(m,m)
    lines.append("|"+name+"|"+"|".join(f"{v:.2%}" for v in metrics)+"|")
lines += ["","Graph 单独评测取前 10，候选覆盖取 Graph 前 50 中的前 30。RRF 融合 Graph 与 Dense 各 50 条，常数 60。两路重排各取前 30。", "",
          "## 逐题 Recall@5 对比",""]
for base,m in [("Graph","GraphRerank"),("RRF","Rerank"),("GraphRerank","Rerank")]:
    diffs = [recall(r,m)-recall(r,base) for r in rows]
    lines.append(f"- {base} → {m} 提升 {sum(d>0 for d in diffs)} 题，下降 {sum(d<0 for d in diffs)} 题，平均变化 {100*mean(diffs):+.2f} 个百分点。")
    for sign in [1,-1]:
        idx = next((i for i,d in enumerate(diffs) if sign*d>0),None)
        if idx is not None:
            r = rows[idx]
            lines.append(f'  - 第 {idx+1} 题 {r["question"]} 证据覆盖从 {recall(r,base):.0%} 变为 {recall(r,m):.0%}。')
lines += ["","## 费用估算","", "按账单每百万输入 tokens 0.14 元估算，未扣优惠。逻辑用量含缓存复用。",""]
for name,n in costs.items():
    unit = "一次建库" if name=="index" else "每千题"
    lines.append(f"- {name} 共 {n:,} tokens，{unit}约 {price*n*(1 if name=='index' else 1000/len(rows)):.4f} 元。")
lines += ["",f"本轮新增调用估算 {sum(map(int,ledger.read_text().split()))*price:.4f} 元，未确认用量的重试按预留值计。以平台账单为准。","",
          f"数据 SHA256 `{sha256(Path('.cache/official.json').read_bytes()).hexdigest()}`",
          "",f"模型 {a['embedding']}（{a['dimension']} 维）和 {a['reranker']}。本次仅评价检索，未测最终回答。"]
lines += ["","## 各对话的 API 请求延迟范围（毫秒）","",
          "包含网络等待，按各组独立计算分位数后取范围。向量按最多 8 条一批发送，重排每题一次。","",
          "|阶段|逻辑请求数|P50 范围|P95 范围|","|---|---:|---:|---:|"]
for name, groups in timing.items():
    ranges = []
    for k in ("p50_ms","p95_ms"):
        values = [g[k] for g in groups]
        ranges.append(f"{min(values):.0f}–{max(values):.0f}")
    lines.append(f"|{name}|{sum(g['requests'] for g in groups)}|"+"|".join(ranges)+"|")
lines += ["","查询指令为 `Instruct: Retrieve conversation evidence that answers the question.`，换行后接 `Query: ` 和原题。","",
          "本机保留缓存时，执行 python full_sf.py 后执行 python report_sf.py 可离线复核。"]
Path("full_results.json").write_text(json.dumps(rows,ensure_ascii=False),encoding="utf8")
Path("FULL.md").write_text("\n".join(lines)+"\n",encoding="utf8")
print("\n".join(lines))
