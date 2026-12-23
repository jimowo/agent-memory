from bench_consistency import *
from consistency_rc import respond
from concurrent.futures import ThreadPoolExecutor
import regression_cr
def verify(r):
    i=r["id"]
    c=items[int(i[1:])-1][0]["conversation"] if i[0]=="P" else int(i[1:].split("-")[0])
    decision,h=respond(r["question"],docs[c],r["refs"],caps[c])
    x=run(r)
    assert h==x["signals"] and decision==apply(r["decision"],h,"OS"),i
    return x
if __name__=="__main__":
    panel=[run(r) for r in data if r["id"] in labels]
    assert len(panel)==30
    with ThreadPoolExecutor(12) as pool:full=list(pool.map(verify,data))
    assert len(full)==len({r["id"] for r in full})==1979
    assert panel==[x for x in full if x["id"] in labels]
    lines=["# v0.10 RC 一致性校验消融","",
        "RC 的 1979 条逐题输出与三套评分保存在 [冻结目录](../rc_frozen/manifest.json)。运行前校验输入与快照的 SHA-256。使用 CloseRouter 历史缓存逐题重放实际回答入口，与冻结决策上应用相同开关的结果核对。O 为事件对象，S 为主体与行为，OS 任一命中即拒答，不改写原答案，不改变既有前提纠正。","",
        "对象校验依赖英文分类词表，按同会话邻近证据查找其他对象，要求问题所指对象未出现并检查答案词项关联。主体校验检查提问者与紧邻回答者、共享话题和第一人称，排除发言者自身陈述、否定回答等情况。规则可能把相邻话题误当同一事件。","",
        "## 30 题诊断集","","|组|事件拦截 /17|主体拦截 /13|仍误答 /30|","|---|---:|---:|---:|"]
    for a in ("RC","O","S","OS"):
        v=Counter(labels[r["id"]] for r in panel if r["states"][a]["credit"]=="R")
        lines.append(f"|{a}|{v['E']}|{v['S']}|{30-sum(v.values())}|")
    lines+=["","## 全量回归","","|组|正确 /1533|准确率|拒答|拒答率|可答误答|严格负误答 /446|纠正后负误答 /446|其余1949题变化|","|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for a in ("RC","O","S","OS"):
        z=Counter((x["id"][0],m,x["states"][a][m]) for x in full for m in ("strict","credit"))
        c,h,w,n,b=[z[k,m,t] for k,m,t in [('P','strict','C'),('P','strict','R'),('P','strict','W'),('N','strict','W'),('N','credit','W')]]
        assert c+h+w==1533 and z['N','strict','R']+n==446
        rest=sum(x["states"][a]!=x["states"]["RC"] for x in full if x["id"] not in labels)
        lines.append(f"|{a}|{c}|{c/1533:.3%}|{h}|{h/1533:.3%}|{w}|{n} ({n/446:.2%})|{b} ({b/446:.2%})|{rest}|")
    lines+=["","严格口径只读取正式回答，纠正口径沿用已审计的有效纠正。首轮主体规则误拦 P613、P614、P687、P1043，复核后增加同一发言的后续陈述、其他首人称证据、否定回复和话题匹配保护。对象规则也增加了局部证据限制。本轮调整看过全量数据，所有净收益集中在诊断题，不是独立泛化验证。","",
      "从 memo-field 执行 python -X utf8 report_consistency.py 可离线复现。冻结脚本只供初次归档，不重复运行。","","## 诊断题结果","","|编号|问题|触发证据|","|---|---|---|"]
    lookup={x['id']:x for x in data}
    for x in panel:
        lines.append("|"+x["id"]+"|"+lookup[x["id"]]["question"]+"|"+(json.dumps(x["signals"]) if x["signals"] else "保留原答")+"|")
    for f,rs in [('panel',panel),('full',full)]:
        (out/(f+'.jsonl')).write_text(''.join(json.dumps(x)+'\n' for x in rs))
    (out/'REPORT.md').write_text('\n'.join(lines),encoding='utf8')
    print('\n'.join(lines[7:22]))
