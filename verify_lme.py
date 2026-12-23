import longmem_rc as lm
from consistency_rc import respond
from collections import Counter
import json
lm.validate()
items=json.loads(lm.src.read_bytes())
records={r['id']:r for r in map(json.loads,(lm.root/'results.jsonl').read_bytes().splitlines())}
lm.rank={x['id']:x['refs'] for x in map(json.loads,(lm.root/'graph.jsonl').read_bytes().splitlines())}
def replay(x):
    r=records[x['question_id']]
    assert lm.evaluate(x)==r
    d=lm.history(x)
    q=x["question"]+" [Question date: "+x["question_date"]+". I refers to user.]"
    decision,h=respond(q,d,r['refs'],{})
    assert decision['answer']==r['answers']['RC2'] and h==r['trace']['signals']
with lm.ThreadPoolExecutor(10) as pool:list(pool.map(replay,items))
print("Verified",len(records),Counter(k for r in records.values() for k in r['trace']['signals']))
