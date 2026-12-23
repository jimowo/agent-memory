import json
rows={int(k):v for k,v in json.load(open('v09/time/raw.json',encoding='utf8')).items()}
for i,r in rows.items():
 if r['mc'] and not r['correct']:
  text=' '.join(r['docs'][k]['date'][2:]+' '+r['docs'][k]['text'].split(': ',1)[-1][:93] for k in r['gold'])
  print(i,r['question'][:62],text[:160])
