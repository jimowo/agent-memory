from review_cr import *
for i,x in cases.items():
 r=x['r'];ev=x['ev']
 g=x['gold']
 print(i,','.join(k for k in g if k in ev) or '-', ' '.join(v["text"][:88] for v in list(g.values())[:1] if v), '/',str(r['notes'])[:78])
