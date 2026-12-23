"""Single-variant post-reader. Caller supplies liteFTP answer and evidence, not evaluation metadata."""
from events_v015 import active,protect,ledger,review,sequence,risky,check,REFUSE,unique
from proof_v015 import needs_proof,extract_fact

def answer(q,stamp,d,order,graph,dense,refs,first,prior,variant):
    """first is ARS, prior is liteFTP. refs are the deduplicated liteFTP reading keys."""
    if variant not in ('ABCD','ABCD2','BCD2'):raise ValueError(variant)
    if not sequence(q):
        if variant.endswith('2'):
            if needs_proof(q,prior) and extract_fact(q,stamp,d,refs)[0]=='missing':return REFUSE
        elif risky(q,prior):
            try:return check(q,stamp,prior,d,refs)[0]
            except ValueError as e:
                if str(e)!='invalid output':raise
        return prior
    extra=[]
    if variant.startswith('A'):
        try:extra=active(q,d,refs)
        except ValueError as e:
            if str(e)!='invalid output':raise
    keys=unique(refs+extra+protect(d,graph,dense,order))
    try:
        fresh,_=ledger(q,stamp,d,keys)
        if fresh:return fresh
    except ValueError as e:
        if str(e)!='invalid output':raise
    if keys!=refs:
        try:return review(q,stamp,d,keys,first,False)[0]
        except ValueError as e:
            if str(e)!='invalid output':raise
    return prior

def replay():
    from report_ablation_v015 import prepare,merge,lm,run_dir,sys
    from optimize_v014 import Meter,local,patch
    if '--execute' in sys.argv:raise ValueError('offline only')
    for name in ['beam','long']:
        data,old,ranks,graph,hybrid=prepare(name)
        rows=merge(name)
        local.folder=run_dir/name
        local.calls=[]
        with patch.object(lm.api,'Chat',Meter):
            for i,x in data.items():
                order,initial=ranks[i]
                history=lm.history(x)
                prior=old[i]['answers']['liteFTP']
                refs=unique((order[:30] if old[i]['full_scan'] else initial)+(old[i]['recall'] if old[i]['lite_scan'] else []))
                for a in ('ABCD','ABCD2','BCD2'):
                    p=answer(x['question'],x['question_date'],history,order,graph[i]['refs'],hybrid[i]['dense'],refs,old[i]['answers']['B'],prior,a)
                    assert p==rows[i]['answers'][a],(i,a)
        print(name,len(rows),'x 3 verified')
if __name__=='__main__':replay()
