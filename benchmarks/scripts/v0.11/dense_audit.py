from freeze_hybrid import *
import hybrid_v011 as h
import numpy as np
def run():
    assert "--execute" not in sys.argv
    validate()
    errors={r['id']:r for r in read(audit/"errors.jsonl")}
    orig=h.rank_one
    def ranks(i,x,graph,idx,mat):
        row=orig(i,x,graph,idx,mat)
        if i in errors:
            d=lm.history(x)
            keys=list(d)
            scores=np.einsum("ij,j->i",mat[[idx[h.prefix(v)] for v in d.values()]],mat[idx[x["question"]]])
            order=[keys[j] for j in np.argsort(-scores,kind="stable")]
            assert order[:50]==row["dense"]
            for z in errors[i]["marks"]:
                z["dense_rank"]=order.index(z["ref"])+1
        return row
    with patch.object(h,"rank_one",ranks),patch.object(sys,"argv",["dense_audit.py","--verify"]):h.build()
    (audit/"ranks.jsonl").write_text("".join(json.dumps(r)+"\n" for r in errors.values()))
if __name__=="__main__":run()
