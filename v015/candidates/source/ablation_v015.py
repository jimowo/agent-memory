from eval_beam_v014 import dataset,grade,Meter,local
from optimize_v014 import inputs,work,read,index,Path,lm,sys,patch,checkpoint,depth,json
from freeze_v014 import freeze,frozen
from events_v015 import infer,sequence,risky
import rank_v012 as m
from collections import Counter
run_dir=Path('v015/ablation')
def prepare(name):
    freeze()
    folder=frozen/'source/v014'/name
    old=index(folder/'results.jsonl')
    if name=='beam':
        data=dataset()
        ranks={i:(r['order'],r['order'][:depth(data[i]['question'])]) for i,r in index(folder/'ranks.jsonl').items()}
        graph=index(folder/'graph.jsonl')
        hybrid=index(folder/'hybrid.jsonl')
    else:
        data,raw,_=inputs()
        ranks={i:z[:2] for i,z in raw.items()}
        graph=index(lm.root/'graph.jsonl')
        hybrid={}
        for p in [m.out/'hybrid.jsonl',m.negfiles[0],work/'hybrid.jsonl']:hybrid.update(index(p))
    assert data.keys()==old.keys()==ranks.keys()
    return data,old,ranks,graph,hybrid
def run(name):
    data,old,ranks,graph,hybrid=prepare(name)
    folder=run_dir/name
    folder.mkdir(parents=True,exist_ok=True)
    print(name,Counter('sequence' if sequence(x['question']) else 'check' if risky(x['question'],old[i]['answers']['liteFTP']) else 'unchanged' for i,x in data.items()),flush=True)
    def one(i):
        local.folder=folder
        local.calls=[]
        x=data[i]
        order,initial=ranks[i]
        g=graph[i]['refs']
        v=hybrid[i]['dense']
        assert set(order)==set(m.protected(g,v)),i
        r=infer(x['question'],x['question_date'],lm.history(x),order,initial,g,v,old[i])
        scores={p:old[i]['correct'][a] for a,p in old[i]['answers'].items()}
        for p in r['answers'].values():
            if p not in scores:scores[p]=grade(x,p) if name=='beam' else lm.grade(x,p,i.endswith('_abs'))
        return dict(id=i,category=x['question_type'],correct={a:scores[p] for a,p in r['answers'].items()},**r)
    with patch.object(lm.api,'Chat',Meter):
        checkpoint(folder/'results.jsonl',data,one,24)
if __name__=='__main__':run(sys.argv[1])
