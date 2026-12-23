from time_compare import *
rows={int(k):r for k,r in json.loads((root/'traces.json').read_bytes()).items()}
def same(a,b):
 return str(a).lower().strip(' .')==str(b).lower().strip(' .') or (normdate(a)!=None and normdate(a)==normdate(b))
for i,r in rows.items():
 if r["mc"] and not r["correct"]:continue
 t=r["reference"];a=r["mb"];b=r["prediction"]
 if not same(t,a) or not same(t,b):print(i,str(r['mc'])+str(r['correct']),str(t)[:30],a[:27] if not same(t,a) else '=',b[:28] if not same(t,b) else '=')
