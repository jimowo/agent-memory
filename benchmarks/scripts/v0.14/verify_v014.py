"""Replay selected variants in isolation from model caches."""
import optimize_v014 as m
from concurrent.futures import ThreadPoolExecutor

def verify():
    if "--execute" in m.sys.argv:raise ValueError("cache only")
    data,bases,_=m.inputs()
    folder=m.out/"long"
    rows=m.index(folder/"results.jsonl")
    assert rows.keys()==data.keys()
    def one(i):
        x=data[i]
        d=m.lm.history(x)
        for a in ("liteFTP","liteFTPG","FTPG"):
            r=m.evaluate(x,d,bases[i],folder,only=a)
            for k in ("answers","expense"):
                assert r[k][a]==rows[i][k][a],(i,a,k)
            assert r["expense"][a][0]==len(m.local.calls)
    with m.patch.object(m.lm.api,"Chat",m.Meter),ThreadPoolExecutor(8) as ex:
        list(ex.map(one,data))
    print("Verified 3 standalone variants across 500 questions")
if __name__=="__main__":verify()
