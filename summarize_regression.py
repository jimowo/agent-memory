from conditional_v08 import read,root,refusal,modes
from collections import Counter
import json
rows=read(root/'regression.jsonl')
base={(r['i'],r['mode']):r for r in read('v08/scores.jsonl')}
pilot={r['i'] for r in json.loads((root/'pilot.json').read_bytes())}
assert len(pilot)==49 and len(rows)==len(base)==4599 and {(r['i'],r['mode']) for r in rows}==set(base)
def state(p,c):
    if refusal(p):
        assert not c
        return 'R'
    return 'C' if c else 'W'
for r in rows:
    b=base[r['i'],r['mode']]
    assert (b['final'],b['answer'],b['question'],r['i'] in pilot)==(r['before'],r['baseline'],r['question'],r['pilot'])
    r['transition']=state(r['baseline'],r['before'])+state(r['prediction'],r['correct'])
doc=['# v0.8 条件过滤回归明细','']
for group in ['全量','其余题','开发题']:
    doc+=['## '+group,'','|路线|样本|原正确|新正确|原拒答|新拒答|错转对|拒转对|对转错|拒转错|对转拒|错转拒|原误答|新误答|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for m in modes:
        a=[r for r in rows if r['mode']==m and (group=='全量' or r['pilot']==(group=='开发题'))]
        c=Counter(r['transition'] for r in a)
        n=len(a)
        def num(s,k):return sum(v for t,v in c.items() if t[k]==s)
        def pct(s,k):
            x=num(s,k)
            return f'{x} ({x/n:.2%})'
        fields=[m,n,pct('C',0),pct('C',1),pct('R',0),pct('R',1),*[c[k] for k in ['WC','RC','CW','RW','CR','WR']],pct('W',0),pct('W',1)]
        doc.append('|'+'|'.join(map(str,fields))+'|')
        print(doc[-1],round((num('C',1)-num('C',0))*100/n,2))
        if group=='其余题':
            original=read('v07/answers.jsonl')
            conv={j['i']:j['conversation'] for j in original}
            print([sum(r['correct']-r['before'] for r in a if conv[r['i']]==i) for i in range(1,11)],Counter(r["method"] for r in a))
    doc.append('')
(root/'metrics.md').write_text('\n'.join(doc),encoding='utf8')
hold=[r for r in rows if not r['pilot']]
errors=[r for r in hold if r['transition'] in ('CW','RW')]
print(len(set(r['i'] for r in errors)),Counter(r['transition'] for r in hold))
(root/'new_errors.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in errors),encoding='utf8')
