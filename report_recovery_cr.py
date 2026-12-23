from run_recovery_cr import *
from recover_cr import context,corroborated
from regression_cr import inputs
names=dict(T="时间推理",S="主体归属",E="事件错配",I="证据不足",L="标注冲突或疑似冲突")
labels={k:(c,d) for k,c,d in (s.split(' ',2) for s in (dest/'labels.txt').read_text(encoding='utf-8-sig').splitlines())}
assert set(labels)=={k for k in scores if affected(k)}
base={r['id']:r for r in rows}
lines=["# 剩余 66 题复核与保守恢复","","冻结原始打分。正例指 v0.9 判对、选择性方案拒答，负例按前提纠正评分统计，包含一条错误纠正。每题按主要矛盾人工单选。标注冲突含疑似项，不据此改分。","","|样本|"+"|".join(names.values())+"|","|---|---:|---:|---:|---:|---:|"]
for a,n in [('P',19),('N',47)]:
 cnt=Counter(v[0] for i,v in labels.items() if i.startswith(a))
 assert sum(cnt.values())==n
 lines.append('|'+a+'|'+'|'.join(f'{cnt[k]} ({cnt[k]/n:.1%})' for k in names)+'|')
lines+=["","## 同题回放","","仅在 X 类、原主体核验 OK、原 v0.9 实质回答且 B 导致拒答时，补读首条命中前两轮和后一轮。宽松版用候选词重合和 DeepSeek 二次核验，收紧后要求前序同主体图片描述与对话相互支持，或有同主题连续问答且候选关键词全部出现。图片描述是数据集自带的 blip_caption，无需读取图片。纯文本组移除全部图片描述。","","|策略|答对|准确率|拒答|拒答率|可答题误答|严格负误答|纠正后负误答|","|---|---:|---:|---:|---:|---:|---:|---:|"]
for name,arm in [('v0.9','v09'),('全量 B','B'),('选择性','selective'),('宽松恢复','broad'),('收紧纯文本','text'),('收紧含图片描述','run')]:
 z=Counter()
 result={}
 if arm in ('run','text','broad'):
  result={r['id']:r for r in map(json.loads,(dest/(arm+'.jsonl')).read_bytes().splitlines())}
  assert len(result)==1979 and result.keys()==scores.keys()
 for i,s in scores.items():
  for mode in ('strict','credit'):
   score=s['states'][mode]['selective' if result else arm]
   if result and result[i]['decision']!=s['decision']:
    assert score=='R' and result[i]['decision']['answer']==base[i]['answers']['v09']
    score=s['states'][mode]['v09']
   z[mode,i[0],score]+=1
 c,h,w,n,b=[z[m,k,a] for m,k,a in [('strict','P','C'),('strict','P','R'),('strict','P','W'),('strict','N','W'),('credit','N','W')]]
 assert c+h+w==1533
 lines.append(f"|{name}|{c}|{c/1533:.3%}|{h}|{h/1533:.2%}|{w}|{n} ({n/446:.2%})|{b} ({b/446:.2%})|")
lines+=["","## 防误放检查",""]
jobs={i:(q,d,refs) for i,q,d,refs,_,_ in inputs()}
for i,r in result.items():
 if r["decision"]["via"]!="context":continue
 q,d,refs=jobs[i]
 p=r['decision']['answer']
 ev=r['evidence']
 captions={k:v['caption'] for k,v in ev['dialogue'].items() if 'caption' in v}
 def ok(query,doc):return corroborated(context(query,p,doc,refs,captions),refs[0])
 assert ok(q,d)
 swapped=q
 for v in ev['dialogue'].values():
  swapped=swapped.replace(v['text'].split(':')[0],'OtherPerson')
 assert not ok(swapped,d)
 reduced={k:v for k,v in d.items() if k not in ev['new_links']}
 assert not ok(q,reduced)
 lines.append(f"- {i} 补充 {'、'.join(ev['new_links'])}。替换题中人物或移除新增证据均未放行。")
lines+=["","同一题集用于发现问题、收紧条件和回放。没有新增误答仅限此次数据。图片描述可能有误，不等同于原图认证。未调整默认配置。","","## 逐题复核","","|编号|问题|候选|主因|复核意见|","|---|---|---|---|---|"]
for i,(k,note) in labels.items():
 r=base[i]
 lines.append("|"+"|".join(x.replace("|","／").replace("\n"," ") for x in [i,r['question'],r['trace']['candidate'],names[k],note])+"|")
(dest/"REPORT.md").write_text("\n".join(lines),encoding="utf8")
print("\n".join(lines[12:25]))
