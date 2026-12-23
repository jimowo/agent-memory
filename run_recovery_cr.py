from remaining_cr import *
from recover_cr import recover
from regression_cr import inputs
from selective_cr import decide
dest=root/"selective"/"recovery"
dest.mkdir(exist_ok=True)
def run(use_caps=True):
    caps={j:{x["dia_id"]:x["blip_caption"] for k,v in sample["conversation"].items() if re.fullmatch(r"session_\d+",k) for x in v if x.get("blip_caption")} for j,sample in enumerate(raw,1)}
    byid={r['id']:r for r in rows}
    out=[]
    for i,q,d,refs,_,_ in inputs():
        r=byid[i];s=scores[i]
        c=items[int(i[1:])-1][0]["conversation"] if i[0]=='P' else int(i[1:].split('-')[0])
        args=r["state"],r["trace"],r["answers"]["v09"]
        cur=decide(q,d,refs,*args)
        assert cur==s["decision"]
        new,ev=recover(q,d,refs,caps[c] if use_caps else {},*args,cur)
        if ev:print(i,new["via"],ev["new_links"],q,flush=True)
        out.append(dict(id=i,decision=new,evidence=ev))
    assert len(out)==len(set(x['id'] for x in out))==1979
    (dest/("run.jsonl" if use_caps else "text.jsonl")).write_text("".join(json.dumps(x)+"\n" for x in out))
if __name__=="__main__":run()
