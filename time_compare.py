from collections import defaultdict,deque,Counter
from pathlib import Path
import json,re
from qa_v3 import load
from blind_v08 import normdate
from reader import token_f1
root=Path("v09/time")
def build():
    mb=defaultdict(deque)
    for k,group in json.loads(Path('.cache/memobase.json').read_bytes()).items():
        for x in group:mb[int(k)+1,x['question'],str(x['answer'])].append(x)
    ours={r['i']:r for r in map(json.loads,Path('comparison/replay.jsonl').read_bytes().splitlines()) if r['mode']=='Rerank'}
    rows={}
    for i,(r,docs,t) in enumerate(load(),1):
        other=mb[r['conversation'],r['question'],str(t)].popleft()
        if r['category']!=2:continue
        a=ours[i]
        assert a['reference']==t and a['question']==other['question'] and int(other['category'])==2
        vis=a['refs'] if a['fallback'] or a['retried'] else a['kept']
        rows[i]=dict(**a,mb=other['response'],mc=int(other['llm_score']),gold=r['gold'],visible=vis,
          docs={k:docs[k] for k in dict.fromkeys(r['gold']+a['refs'])},conv=r['conversation'])
    assert len(rows)==320
    return rows
if __name__=='__main__':
 rows=build()
 print(Counter((r['mc'],r['correct']) for r in rows.values()))
 root.mkdir(exist_ok=True,parents=True)
 (root/'raw.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for i,r in rows.items():
    if r['mc'] and not r['correct']:
        print(i,''.join('V' if k in r['visible'] else 'D' if k in r['refs'] else '-' for k in r['gold']),str(r['reference'])[:40], '|',r['mb'][:32],'|',r['prediction'][:34])
