from error_cases import marked
from freeze_hybrid import *
from unittest.mock import patch
import hybrid_v011 as h
import numpy as np
def run():
    validate()
    assert "--execute" not in sys.argv
    partial={r["id"] for r in read(audit/"ranks.jsonl") if any(z["stage"]!="hit" for z in r["marks"])}
    assert len(partial)==35
    orig=h.rank_one
    def row(i,x,graph,idx,mat):
        result=orig(i,x,graph,idx,mat)
        d=lm.history(x)
        keys=list(d)
        sims=np.einsum("ij,j->i",mat[[idx[h.prefix(v)] for v in d.values()]],mat[idx[x["question"]]])
        dense=[keys[j] for j in np.argsort(-sims,kind="stable")[:100]]
        assert dense[:50]==result['dense']
        gold=set(marked(x))
        output={}
        for n in (50,100):
            scores={}
            for branch in [graph,dense[:n]]:
                for j,k in enumerate(branch,1):scores[k]=scores.get(k,0)+1/(60+j)
            order=sorted(scores,key=scores.get,reverse=True)
            if n==50:assert order[:30]==result['pool']
            for size in (30,50,150):
                found=gold.intersection(order[:size])
                output[f"{n}/{size}"]=[len(found),int(found==gold)]
        results[i]=output
        return result
    results={}
    with patch.object(h,"rank_one",row),patch.object(sys,"argv",["pool_audit.py","--verify"]):h.build()
    assert len(results)==320
    lines=["# 固定阅读预算前的候选覆盖模拟","","Graph 固定前 50，RRF 常数 60。直接以原向量重算，使用相同的稳定排序。仅分析进入重排器之前的候选，未对新候选重排或重新回答。后续实验应固定阅读前 10 条。","","|向量深度|融合深度|35 题命中发言 / 121|35 题齐全|320 题齐全|","|---|---|---|---|---|"]
    for k in sorted(next(iter(results.values())),key=lambda s:tuple(map(int,s.split('/')))):
        a,b=k.split("/")
        if b=="150":b="并集"
        lines.append(f"|{a}|{b}|{sum(results[i][k][0] for i in partial)}|{sum(results[i][k][1] for i in partial)}|{sum(r[k][1] for r in results.values())}|")
    (audit/"pools.md").write_text("\n".join(lines),encoding="utf8")
    print("\n".join(lines[-6:]))
if __name__=="__main__":run()
