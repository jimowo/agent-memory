"""Cross the independent reader with each evidence route; share identical contexts."""
from ablation_v015 import *
from events_v015 import ledger,unique
def run(name,partial=False):
    data,old,ranks,g,v=prepare(name)
    folder=run_dir/name
    rows=index(folder/'results.jsonl')
    if not partial:assert rows.keys()==data.keys()
    def one(i):
        local.folder=folder
        local.calls=[]
        r=rows[i]
        x=data[i]
        marks={p:r['correct'][a] for a,p in r['answers'].items()}
        answers={}
        trace={}
        for tag,k in [('A','added'),('B','protected')]:
            a=tag+'C'
            p=r['answers']['liteFTP']
            if sequence(x['question']):
                keys=unique(r['refs']+r[k])
                try:
                    ans,trace[a]=ledger(x['question'],x['question_date'],lm.history(x),keys)
                except ValueError as exc:
                    if str(exc)!='invalid output':raise
                    ans,trace[a]=None,'INVALID'
                p=ans or r['answers'][tag]
            if p not in marks:marks[p]=grade(x,p) if name=='beam' else lm.grade(x,p,i.endswith('_abs'))
            answers[a]=p
        return dict(id=i,answers=answers,correct={a:marks[p] for a,p in answers.items()},trace=trace)
    with patch.object(lm.api,'Chat',Meter):checkpoint(folder/'cross.jsonl',rows,one,14)
if __name__=='__main__':run(sys.argv[1],"--partial" in sys.argv)
