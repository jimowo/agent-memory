import json,re
from pathlib import Path
from qa_v3 import load
from reader_v010 import evidence
from collections import Counter
root=Path("v010/closerouter")
rows=sorted(map(json.loads,(root/"rows.jsonl").read_bytes().splitlines()),key=lambda x:(x['id'][0],int(x['id'][1:].split('-')[0])))
items=load()
docs={r["conversation"]:d for r,d,t in items}
raw=json.loads(Path("locomo10.json").read_bytes())
cases={}
for r in rows:
 i=r["id"]
 if i.startswith('P'):
    if r["scores"]["v09"]!="C" or r["scores"]["B"]!="R":continue
    rank,d,_=items[int(i[1:])-1]
    gold=rank["gold"]
 else:
    if r["scores"]["B"]!="W":continue
    c,n=map(int,i[1:].split('-'))
    d=docs[c];qa=raw[c-1]['qa'][n]
    assert qa['question']==r['question']
    gold=re.findall(r'D\d+:\d+',' '.join(qa["evidence"]))
 _,ev=evidence(d,r["refs"],r["trace"])
 cases[i]=dict(r=r,ev=ev,gold={k:d.get(k) for k in gold})
if __name__=="__main__":
 for i,x in cases.items():
    r=x['r']
    print(i,r['state']['flag'],r['question'],'|',str(r['trace']['candidate'])[:85],(' / '+str(r['target'])[:65]) if i[0]=='P' else '')
