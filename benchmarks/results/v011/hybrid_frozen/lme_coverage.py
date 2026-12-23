"""Post-hoc only. Never provide annotated turns or labels to retrieval or inference."""
from longmem_rc import root,src,json,history,arms,refusal
from report_lme import names
from collections import Counter
from statistics import mean
def coverage(x,refs):
    turns=set()
    for j,s in enumerate(x["haystack_sessions"]):
        n=0
        for t in s:
            if t.get("has_answer") is True:turns.add((j,n))
            n+=(len(t["role"]+": "+t["content"])+14999)//15000
    observed={tuple(map(int,k[1:].split(":"))) for k in refs}
    return len(turns),len(turns & observed)

def analyze():
    ranks={r["id"]:r["refs"] for r in map(json.loads,(root/"graph.jsonl").read_bytes().splitlines())}
    rows={r["id"]:r for r in map(json.loads,(root/"results.jsonl").read_bytes().splitlines())}
    samples=json.loads(src.read_bytes())
    checks=[]
    for x in samples:
        i=x["question_id"]
        if i.endswith("_abs"):continue
        d=history(x)
        assert set(ranks[i])<=d.keys()
        n,k=coverage(x,ranks[i][:5])
        m,l=coverage(x,ranks[i])
        assert n==m and k<=l
        if i in rows:assert ranks[i][:5]==rows[i]["refs"]
        checks.append((i,x["question_type"],n,k,l))
    assert len(checks)==470
    text=["# 标注发言覆盖诊断","","仅在检索完成后使用 has_answer 标记。发言分块时以首块代表整轮，前五条覆盖不等于最终上下文，后续可能过滤或补检。分组准确率是相关性描述。","","|类别|有标注|前五齐全|前五部分|前五未命中|前五十齐全|齐全 RC2|缺失 RC2|","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for t,name in [('all','可回答合计'),*names.items()]:
        sel=[z for z in checks if (t=='all' or z[1]==t) and z[2]]
        full=[i for i,_,n,k,l in sel if k==n]
        missing=[i for i,_,n,k,l in sel if k<n]
        def acc(ids):
            return f"{mean(rows[i]['correct']['RC2'] for i in ids):.2%}" if ids and len(rows)==500 else "—"
        text.append(f"|{name}|{len(sel)}|{len(full)}|{sum(0<k<n for i,_,n,k,l in sel)}|{sum(k==0 for i,_,n,k,l in sel)}|{sum(l==n for i,_,n,k,l in sel)}|{acc(full)}|{acc(missing)}|")
    print("\n".join(text[5:]))
    if len(rows)==500:
        (root/'coverage.md').write_text('\n'.join(text),encoding='utf8')
        (root/'coverage.json').write_text(json.dumps({i:dict(marked=n,top5=k,top50=l) for i,_,n,k,l in checks},indent=2))
if __name__=="__main__":analyze()
