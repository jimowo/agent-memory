from time_compare import *
from ablate_v08 import answer,retry
d=json.loads((root/'traces.json').read_bytes())
for i,r in d.items():
 if r['mc'] and not r['correct'] and r['flag']=='X' and r['prediction']=='insufficient information':
  ev={k:r['docs'][k] for k in r['visible']}
  p=retry(r['question'],ev,r['baseline']) if r['retried'] else (answer(r['question'],ev) if not r['fallback'] and r['filtered'] else r['baseline'])
  print(i,p[:65],r['check'])
  r['before_guard']=p
(root/'guard.json').write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
