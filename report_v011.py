"""Post-hoc paired evaluation. No scoring annotations enter the selector."""
from pathlib import Path
from collections import defaultdict
from statistics import mean
from lme_v011 import lm,read,out,inputs,arms,cats,session,select
from lme_coverage import coverage
from report_lme import exact,names
from hybrid_v011 import fuse
import json,hashlib

labels=dict(RC2="RC2",top10="Top 10",diverse="多样性",events="多事件",hybrid="混合")
def metrics(x,refs):
    n,k=coverage(x,refs)
    assert n>0
    keys={session(r) for r in refs}
    sessions={x["haystack_session_ids"][int(k[1:])] for k in keys}
    gold=set(x["answer_session_ids"])
    return dict(marked=n,hits=k,recall=k/n,full=int(n==k),sessions=len(keys),
                session_recall=len(gold & sessions)/len(gold),session_full=int(gold<=sessions))

def collect():
    data,g=inputs()
    base={r["id"]:r for r in read(lm.root/"results.jsonl")}
    hy={r["id"]:r for r in read(out/"hybrid.jsonl")}
    raw=read(out/"results.jsonl")+read(out/"answers_hybrid.jsonl")
    results={(r["arm"],r["id"]):r for r in raw}
    assert len(raw)==len(results)==1280 and hy.keys()==data.keys()
    rows=[]
    for i,x in data.items():
        b=base[i]
        assert b["question"]==x["question"] and b["target"]==x["answer"] and b["refs"]==g[i][:5]
        d=lm.history(x)
        h=hy[i]
        assert set(h["dense"])<=d.keys() and h["pool"]==fuse(g[i],h["dense"]) and set(h["refs"])<=set(h["pool"])
        row=dict(id=i,category=x["question_type"],question=x["question"],reference=x["answer"])
        for a in arms:
            if a=="RC2":
                r=dict(refs=b["refs"],trace=b["trace"],answer=b["answers"][a],correct=b["correct"][a])
            else:
                r=results[a,i]
                assert r["refs"]==select(a,x,d,g[i])
            refs=r["refs"]
            assert len(refs)==len(set(refs)) and set(refs)<=d.keys() and r["correct"] in (0,1)
            m=metrics(x,refs)
            row[a]=dict(**m,correct=r["correct"],refusal=int(lm.refusal(r["answer"])),answer=r["answer"],
                        refs=refs,kept_hits=coverage(x,r["trace"]["kept"])[1],via=r["trace"]["via"])
        for name,refs in [("graph50",g[i]),("dense50",h["dense"]),("union",g[i]+h["dense"]),("rrf30",h["pool"])]:
            row[name]=metrics(x,refs)
        rows.append(row)
    assert sum(r["RC2"]["correct"] for r in rows)==192
    return rows

def table(lines,title,cols):
    lines.extend(["","## "+title,"","|"+cols+"|","|"+"---|"*(cols.count("|")+1)])

def pair(group,a,b):
    win=sum(r[a]["correct"]>r[b]["correct"] for r in group)
    loss=sum(r[a]["correct"]<r[b]["correct"] for r in group)
    return win,loss

def build():
    rows=collect()
    (out/"paired.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf8")
    lines=["# v0.11 · LongMemEval-S 检索消融","",
        "沿用[冻结 RC2](../v010/longmem/REPORT.md)和同一份 cleaned S 数据，仅取三类可回答题，排除 _abs。每题在自己的历史中检索。各组都使用 RC2 的阅读、过滤、补检、核验和评分流程。新组支持两位数证据编号。回答用 CloseRouter cannbot-qwen3.8-flash，判分用 deepseek-v4-flash，沿用分类规则和相同请求缓存。属于内部配对评测，不能直接与官方 GPT-4o 成绩比较。",
        "",
        "- RC2 复用 Graph 前 5 的冻结结果。Top 10 直接读 Graph 前 10。",
        "- 多样性从 Graph 前 50 贪心取 10 条，同一会话每入选一条，剩余发言顺延 12 名。",
        "- 多事件在相同会话惩罚上优先覆盖问题中尚未出现的词、用户自述、不同日期和数字，按词集 Jaccard 相似度惩罚重复，按会话日期、会话和轮次合并为时间线。保留原文，发言日可能与实际事件日不同。该组同时改变选择和排序。",
        "- 混合使用硅基流动 Qwen3-Embedding-4B，对每题全部历史按发言前 384 字符做 512 维向量检索，余弦前 50 和 Graph 前 50 用 RRF（常数 60）融合。Qwen3-Reranker-4B 读取前 30 条各前 1600 字符，选前 10。阅读器仍看原文。这一组独立于多事件和多样性。",
        "",
        "齐全指首轮输入涵盖全部 has_answer 标注发言，分块时取首块。发言召回和会话召回按题宏平均。标注只用于事后统计，过滤、回退和补检会改变最终可见证据。标准拒答用 RC2 原规则识别。"]
    groups=[("总计",rows)]+[(names[c],[r for r in rows if r["category"]==c]) for c in cats]
    table(lines,"回答与覆盖","类别|方案|题数|答对|准确率|标准拒答|误答|发言齐全|齐全率|发言召回|会话召回|会话齐全|平均会话数")
    for name,group in groups:
        for a in arms:
            def avg(key):return mean(r[a][key] for r in group)
            def total(key):return sum(r[a][key] for r in group)
            lines.append(f"|{name}|{labels[a]}|{len(group)}|{total('correct')}|{avg('correct'):.2%}|{total('refusal')}|{len(group)-total('correct')-total('refusal')}|{total('full')}|{avg('full'):.2%}|{avg('recall'):.2%}|{avg('session_recall'):.2%}|{total('session_full')}|{avg('sessions'):.2f}|")
    table(lines,"配对变化","类别|对照|方案|新增正确|损失正确|准确率变化 pp|双侧精确 McNemar p|新齐全|其中原错|原错转对|原对转错|失去齐全|齐全但答错¹")
    for name,group in groups:
        for b,a in [("RC2",a) for a in arms[1:]]+[("top10",a) for a in arms[2:]]+[("diverse","events")]:
            w,l=pair(group,a,b)
            gain=[r for r in group if r[a]["full"]>r[b]["full"]]
            loss=[r for r in group if r[a]["full"]<r[b]["full"]]
            gw,gl=pair(gain,a,b)
            wrong=sum(not r[b]["correct"] for r in gain)
            missed=sum(r[a]["full"] and not r[a]["correct"] for r in group)
            lines.append(f"|{name}|{labels[b]}|{labels[a]}|{w}|{l}|{(w-l)*100/len(group):+.2f}|{exact(w,l):.4g}|{len(gain)}|{wrong}|{gw}|{gl}|{len(loss)}|{missed}|")
    lines.extend(["","¹ 末列统计方案全部齐全题中的错误，包括拒答。原错转对、原对转错两列仅统计从不齐全到齐全的题。p 值未做多重校正，覆盖与准确率的关联不代表单独改变覆盖就可产生同等收益。"])
    table(lines,"相对 RC2 的转换分解","方案|发言覆盖变化|题数|原正确|新正确|新增正确|损失正确|净增")
    for a in arms[1:]:
        for title,cond in [
            ("新齐全",lambda x,y:y["full"]>x["full"]),
            ("增加仍不齐",lambda x,y:y["hits"]>x["hits"] and not y["full"]),
            ("命中数相同",lambda x,y:y["hits"]==x["hits"]),
            ("减少",lambda x,y:y["hits"]<x["hits"])]:
            group=[r for r in rows if cond(r["RC2"],r[a])]
            w,l=pair(group,a,"RC2")
            lines.append(f'|{labels[a]}|{title}|{len(group)}|{sum(r["RC2"]["correct"] for r in group)}|{sum(r[a]["correct"] for r in group)}|{w}|{l}|{w-l:+}|')
    table(lines,"混合检索各阶段的发言齐全题数","类别|Graph 50|向量 50|两路并集|RRF 30|重排 10|重排齐全且 Graph 50 不齐|其中答对")
    for name,group in groups:
        counts=[sum(r[a]["full"] for r in group) for a in ["graph50","dense50","union","rrf30","hybrid"]]
        extra=[r for r in group if r["hybrid"]["full"] and not r["graph50"]["full"]]
        lines.append(f"|{name}|"+'|'.join(map(str,counts))+f"|{len(extra)}|{sum(r['hybrid']['correct'] for r in extra)}|")
    table(lines,"多样性与会话内选取","类别|Top 10 齐全但多样性不齐|其中目标会话仍齐全|新增正确|损失正确|其中会话齐全却损失正确|多事件重新齐全|多事件恢复正确²")
    for name,group in groups:
        lost=[r for r in group if r["top10"]["full"] and not r["diverse"]["full"]]
        same=[r for r in lost if r["diverse"]["session_full"]]
        w,l=pair(lost,"diverse","top10")
        recovered=sum(r["top10"]["correct"] and not r["diverse"]["correct"] and r["events"]["correct"] for r in lost)
        lines.append(f"|{name}|{len(lost)}|{len(same)}|{w}|{l}|{pair(same,'diverse','top10')[1]}|{sum(r['events']['full'] for r in lost)}|{recovered}|")
    lines.extend(["","² 仅指 Top 10 答对、多样性答错、多事件再次答对。"])
    table(lines,"证据齐全后仍未答对的题目","方案|齐全题数|齐全题准确率|齐全后拒答|齐全后误答|其中未答对且过滤列表丢失标注|不齐全题准确率")
    for a in arms:
        full=[r[a] for r in rows if r[a]["full"]]
        missed=[r for r in full if not r["correct"]]
        rejected=sum(r["refusal"] for r in missed)
        partial=[r[a] for r in rows if not r[a]["full"]]
        lines.append(f"|{labels[a]}|{len(full)}|{mean(r['correct'] for r in full):.2%}|{rejected}|{len(missed)-rejected}|{sum(r['kept_hits']<r['marked'] for r in missed)}|{mean(r['correct'] for r in partial):.2%}|")
    lines.extend(["","过滤列表丢失标注只用于定位复核，后续流程可能回退或补检，不能直接归因于过滤。"])
    table(lines,"新增请求用量","模型或环节|计入日志的请求数|输入或 API 总 tokens|输出 tokens|缺少用量的请求")
    usage=defaultdict(list)
    for file in ["usage.jsonl","usage_hybrid.jsonl","sf.jsonl"]:
        for a,*u in read(out/file):usage[a].append(u)
    for a,items in sorted(usage.items()):
        lines.append(f"|{a}|{len(items)}|{sum(x[0] or 0 for x in items)}|{sum(x[1] or 0 for x in items if len(x)>1) or '—'}|{sum(x[0] is None for x in items)}|")
    lines.extend(["","仅列本实验成功返回并记账的请求，缓存命中不重复计费。硅基流动列 API 总量，未返回用量时不推算为零。","","逐题对应见 [paired.jsonl](paired.jsonl)，包含答案、正确性、初始证据编号、覆盖和过滤保留数。过滤保留数未计算回退及补检。"])
    table(lines,"逐题复核示例","题号|问题|参考|RC2|Top 10|多样性|多事件|混合|混合初始命中/标注|混合过滤后命中")
    for i in ["2b8f3739","2ce6a0f2","4f54b7c9","830ce83f"]:
        r=next(r for r in rows if r["id"]==i)
        values=[i,r["question"],r["reference"],*(r[a]["answer"] for a in arms)]
        h=r["hybrid"]
        lines.append("|"+"|".join(str(v).replace("|","/").replace(chr(10)," ") for v in values)+f"|{h['hits']}/{h['marked']}|{h['kept_hits']}|")
    lines.extend(["","- 市场销售额题中，RC2 首轮只拿到三笔交易中的一笔，混合组过滤后仍有三笔，合计得到 495 美元。",
                  "- 古董计数题中，混合组保留了茶具、打字机和项链、音乐盒、玻璃器皿的两条原话，仍只回答 2。应复核模型对家传物品的范围判断及跨会话汇总。",
                  "- Rachel 搬家题中，混合组过滤后仍同时有芝加哥和后来搬回郊区的陈述，答案沿用旧地点。仅提高召回无法保证正确处理状态更新。","",
                  "## 复现","",
                  "在 memo-field 目录使用现有数据、RC2 快照及请求缓存。首次缺缓存时仅前两条命令追加 --execute 才会联网。重跑会跳过已保存的题目，第三、四条命令分别离线核验回答与检索。","",
                  "```powershell","python -X utf8 hybrid_v011.py","python -X utf8 lme_v011.py","python -X utf8 verify_v011.py","python -X utf8 hybrid_v011.py --verify","python -X utf8 report_v011.py","python -X utf8 -m unittest -q","```"])
    lines.insert(2,"详见[结论与建议](SUMMARY.md)。")
    (out/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    files=[lm.src,lm.root/"results.jsonl",lm.root/"graph.jsonl",*(out/x for x in ["hybrid.jsonl","answers_hybrid.jsonl","results.jsonl","paired.jsonl"]),*Path(".").glob("*v011.py")]
    (out/"manifest.json").write_text(json.dumps({p.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2))

if __name__=="__main__":build()
