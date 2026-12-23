"""Anonymized independent check of the previously credited answers."""
import blind_v08 as blind
from audit_v09 import build,root,models
from concurrent.futures import ThreadPoolExecutor
import json
cases=build()
blind.data={}
for c in cases:
    j=c['record']
    if j['transition']!='CW':continue
    k=j['i'],j['baseline']
    blind.data[k]=dict(question=j['question'],reference=j['reference'],answer=j['baseline'],source=list(c['payload']['gold'].values()))
with ThreadPoolExecutor(4) as pool:
    votes=dict(pool.map(blind.vote,[(m,k) for k in blind.data for m in models[:2]]))
    extra=[(models[2],k) for k in blind.data if votes[models[0],k]!=votes[models[1],k] or votes[models[0],k]==2]
    votes.update(pool.map(blind.vote,extra))
records=[dict(i=k[0],answer=k[1],votes=[votes[m,k] for m in models if (m,k) in votes]) for k in blind.data]
(root/"old_check.json").write_text(json.dumps(records,indent=2),encoding="utf8")
print(len(records),len(extra))
