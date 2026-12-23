from summary_v09 import *
a=read('votes.jsonl')
for n,x in enumerate(a):
 j=x['record']; p=x['payload'];g=set(p['gold'])
 print(n,''.join(v['label'] for v in x['votes'].values()),str(len(g&set(p['visible'])))+str(len(g&set(p['removed'])))+str(len(g)),str(j["reference"])[:16],j['prediction'].replace('\n',' ')[:19])
