from review_cr import *
scores={x['id']:x for x in map(json.loads,(root/"selective/scores.jsonl").read_bytes().splitlines())}
def affected(i):
 s=scores[i]['states']['credit']
 return s['selective']=='W' if i.startswith('N') else s['v09']=='C' and s['selective']=='R'
if __name__=='__main__':
 for r in rows:
  i=r['id']
  if not affected(i):continue
  print(i,r['question'],r['trace']['candidate'][:65],str(r['target'] or '')[:32])
