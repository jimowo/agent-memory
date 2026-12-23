"""Dense retrieval over each question's own history, paired with Graph."""
import json,sys,threading,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
from full_sf import key
from cached_sf import Cached
from memo_siliconflow import EMBED,RANK,usage_tokens
from lme_v011 import out,inputs,lm,read

cache=Path(".cache/v011")
lock=threading.Lock()
class SF(Cached):
    def settle(self,bound,result):
        with lock,(out/"sf.jsonl").open("a") as f:
            print(json.dumps(["embed" if "data" in result else "rank",usage_tokens(result)]),file=f)

def call(path,**payload):
    return SF(key if "--execute" in sys.argv else None,4,cache).post("/v1/"+path,payload)

def batch(texts):
    r=call("embeddings",model=EMBED,input=texts,dimensions=512)
    rows=sorted(r["data"],key=lambda x:x["index"])
    assert [x["index"] for x in rows]==list(range(len(texts)))
    mat=np.asarray([x["embedding"] for x in rows],dtype=np.float32)
    assert mat.shape==(len(texts),512) and np.isfinite(mat).all()
    norms=np.linalg.norm(mat,axis=1,keepdims=True)
    assert norms.min()>0
    return mat/norms

def prefix(v):
    return v["text"][:384]

def fuse(graph,dense):
    score={}
    for pool in [graph,dense]:
        for j,k in enumerate(pool,1):
            score[k]=score.get(k,0)+1/(60+j)
    return sorted(score,key=score.get,reverse=True)[:30]

def rank_one(i,x,graph,idx,mat):
    d=lm.history(x)
    q=x["question"]
    keys=list(d)
    sims=np.einsum("ij,j->i",mat[[idx[prefix(d[k])] for k in keys]],mat[idx[q]])
    dense=[keys[j] for j in np.argsort(-sims,kind="stable")[:50]]
    pool=fuse(graph,dense)
    r=call("rerank",model=RANK,query=q,documents=[d[k]["text"][:1600] for k in pool],top_n=len(pool))
    order=[v["index"] for v in sorted(r["results"],key=lambda v:-v["relevance_score"])]
    assert sorted(order)==list(range(len(pool)))
    return dict(id=i,dense=dense,pool=pool,refs=[pool[j] for j in order[:10]])

def build():
    cache.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    data,graph=inputs()
    path=out/"hybrid.jsonl"
    existing={r["id"]:r for r in read(path)}
    verify="--verify" in sys.argv
    if verify:
        assert "--execute" not in sys.argv and existing.keys()==data.keys()
    done=set() if verify else set(existing)
    if done==data.keys():return
    texts=sorted({prefix(v) for x in data.values() for v in lm.history(x).values()}|{x["question"] for x in data.values()})
    idx={t:i for i,t in enumerate(texts)}
    mat=np.empty((len(texts),512),np.float32)
    print("texts",len(texts),flush=True)
    with ThreadPoolExecutor(int(os.getenv("SF_WORKERS","10"))) as ex:
        def complete(start):
            for n in range(3):
                try:
                    m=batch(texts[start:start+64])
                    mat[start:start+len(m)]=m
                    return
                except (ValueError,OSError):
                    if n==2:raise
        for start in range(0,len(texts),6400):
            list(ex.map(complete,range(start,min(start+6400,len(texts)),64)))
            print("embedded",min(start+6400,len(texts)),flush=True)
        with path.open("r" if verify else "a") as f:
            jobs=[ex.submit(rank_one,i,x,graph[i],idx,mat) for i,x in data.items() if i not in done]
            for j in as_completed(jobs):
                r=j.result()
                if verify:
                    assert r==existing[r["id"]],r["id"]
                else:
                    print(json.dumps(r),file=f,flush=True)
                done.add(r["id"])
                if len(done)%40==0:print("ranked",len(done),flush=True)
    assert done==data.keys()

if __name__=="__main__":build()
