from pathlib import Path
from collections import defaultdict,deque
from statistics import mean
import json
from blind_v08 import normdate
from reader import token_f1,answer,words
from qa_v3 import load
from cached_sf import Cached
from memo_siliconflow import RANK
root=Path('comparison')
def read(path):return json.loads(Path(path).read_bytes())
replay={(r['i'],r['mode']):r for r in map(json.loads,(root/'replay.jsonl').read_bytes().splitlines())}
ranks=[x for i in range(1,11) for x in read(root/f'rank-{i}.json')]
def lookup(data):
    table=defaultdict(deque)
    for c,q,t,p in data:table[c,q,str(t)].append(p or '')
    return table
mb=lookup((int(i)+1,r['question'],r['answer'],r['response']) for i,group in read('.cache/memobase.json').items() for r in group)
platform=lookup((r['conversation_idx']+1,r['question'],r['ground_truth_answer'],r['cutoff_results']['top_200'].get('generated_answer')) for r in read('.cache/platform.json')['evaluations'])
items=load()
retrieval=defaultdict(list)
qa=defaultdict(list)
modes=['Graph','GraphRerank','Rerank']
details=[]
client=Cached(None,0)
for i,((row,docs,target),rank) in enumerate(zip(items,ranks,strict=True),1):
    q=row['question']
    key=row['conversation'],q,str(target)
    preds={m:replay[i,m]['prediction'] for m in modes}
    for name,table in [('Memobase',mb),('Mem0-platform',platform)]:
        if not table[key]:raise ValueError((name,i,key))
        preds[name]=table[key].popleft()
    for mode,p in preds.items():
        t=normdate(target) if row["category"]==2 else None
        norm_f1=1.0 if t and t==normdate(p) else token_f1(p,target)
        qa[mode].append((token_f1(p,target),words(p)==words(target),row['category'],len(words(p)),norm_f1))
    for pool,mode in [('Graph30','GraphRerank'),('RRF','Rerank')]:
        ids=row[pool]
        res=client.post('/v1/rerank',dict(model=RANK,query=q,documents=[docs[k]['text'] for k in ids],top_n=len(ids)))
        ranked=[ids[x['index']] for x in sorted(res['results'],key=lambda x:-x['relevance_score'])]
        assert ranked==row[mode]
        rank[mode]=ranked[:10]
    assert rank["Graph"]==row["Graph"]
    g=set(row["gold"])
    for m,order in rank.items():
        found=g.intersection(order[:5])
        pred=answer(q,[dict(body=docs[k]['text']) for k in order[:5]])
        retrieval[m].append([*(bool(g.intersection(order[:k])) for k in [1,5,10]),len(found)/len(g),found==g,token_f1(pred,target)])
    details.append(dict(i=i,category=row['category'],retrieval=rank,f1={m:qa[m][-1][0] for m in preds}))
assert len(items)==1533 and len(replay)==4599
for m,rows in retrieval.items():
    print(m,*[round(mean(col)*100,2) for col in zip(*rows)],"multi",round(100*mean(x[4] for x,(r,_,_) in zip(rows,items) if r['category']==1),2))
for m,rows in qa.items():
    print(m,"normalized",round(100*mean(x[4] for x in rows),2),round(100*mean(x[4] for x in rows if x[2]==2),2),"nonTime",round(100*mean(x[0] for x in rows if x[2]!=2),2))
    print(m,round(mean(x[0] for x in rows)*100,2),round(mean(x[1] for x in rows)*100,2),[round(100*mean(x[0] for x in rows if x[2]==k),2) for k in range(1,5)],round(mean(x[3] for x in rows),2),sum(r['correct'] for r in replay.values() if r['mode']==m) if m in modes else 'N/A')
print('same dense top5',sum(r['Mem0'][:5]==r['LangGraph'][:5] for r in ranks))
(root/'scores.jsonl').write_text(''.join(json.dumps(d)+'\n' for d in details))
