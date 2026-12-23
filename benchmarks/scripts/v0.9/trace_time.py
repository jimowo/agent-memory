from time_compare import *
from temporal import candidates
from qa_v3 import select_prompt,chat
rows={int(k):r for k,r in json.loads((root/'raw.json').read_bytes()).items()}
for i,r in rows.items():
 q=r['question']
 ev={k:r['docs'][k] for k in r['visible']}
 opts=candidates(ev) if q.lower().startswith("when ") else {}
 if opts and not r['retried']:
  ids={k:[v["ref"],v["phrase"]] for k,v in opts.items()}
  choice=chat(0,dict(question=q,evidence=ev,time_ids=ids),select_prompt)[0].strip(" .")
  pick=opts.get(choice)
  if pick and pick['value']==r['prediction']:r['picked']=pick
 if r['mc'] and not r['correct']:
  z=r.get('picked')
  if z:print(i,z['phrase'],z['anchor'],ev[z['ref']]['text'][:100])
(root/'traces.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
