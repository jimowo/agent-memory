import os,json,tempfile
from pathlib import Path
from unittest.mock import patch
from collections import defaultdict
from importlib.metadata import version
os.environ["MEM0_TELEMETRY"]="false"
work=tempfile.TemporaryDirectory(dir=".cache",ignore_cleanup_errors=True)
os.environ["MEM0_DIR"]=work.name
from mem0 import Memory
from mem0.memory import main as mm
from mem0.vector_stores.qdrant import Qdrant
mm.capture_event=lambda *a,**kw:None
from qdrant_client import QdrantClient
from langgraph.store.memory import InMemoryStore
from rank_bm25 import BM25Okapi
from qa_v3 import load
from bench_siliconflow import vectors,Client
from reader import words
from memo_field import Field
from graph import event_day
from time import perf_counter
import re

root=Path("comparison")
root.mkdir(exist_ok=True)
def create_store(embedding):
    def store(provider,config):
        return Qdrant(config.collection_name,2560,client=QdrantClient(":memory:"))
    with patch.object(mm.VectorStoreFactory,"create",store),patch.object(mm.EmbedderFactory,"create",return_value=embedding),patch.object(mm.LlmFactory,"create",return_value=None):
        return Memory.from_config(dict(history_db_path=":memory:",version="v1.1"))

def run(i,sample,batch):
    f=Field(":memory:","public","pilot")
    docs={}
    for session,turns in sample["conversation"].items():
        if not re.fullmatch(r"session_\d+",session):continue
        day=event_day(sample["conversation"][session+"_date_time"],"1970-01-01")
        for t in turns:
            ref=t["dia_id"]
            docs[ref]=t["speaker"]+": "+t["text"]
            f.remember(docs[ref],key=f"turnid{len(docs)}",source=ref,session=session,reference_date=day)
    refs=list(docs)
    cache=Client(None,0)
    questions=[j["question"] for j in batch]
    dv=vectors(cache,list(docs.values()))
    qv=vectors(cache,["Instruct: Retrieve conversation evidence that answers the question.\nQuery: "+q for q in questions])
    textvec=dict(zip(docs.values(),dv))
    queryvec=dict(zip(questions,qv))
    class Embedding:
        def embed(self,text,memory_action):
            return (queryvec if memory_action=="search" else textvec)[text]
    mem=create_store(Embedding())
    index=InMemoryStore(index=dict(dims=2560,embed=lambda texts:[textvec[t] if t in textvec else queryvec[t] for t in texts],fields=["text"]))
    assert not textvec.keys() & queryvec.keys()
    bm=BM25Okapi([words(t) for t in docs.values()])
    for k,t in docs.items():
        mem.add(t,user_id="public",metadata={"ref":k},infer=False)
        index.put(("public",),k,{"text":t})
    out=[]
    for row in batch:
        q=row["question"]
        graph=[h['source'] for h in f.recall(q,limit=10)['hits']]
        assert graph==row["Graph"]
        a=mem.search(q,user_id="public",limit=10)
        b=index.search(("public",),query=q,limit=10)
        scores=bm.get_scores(words(q))
        ranks=dict(Graph=graph,Mem0=[v["metadata"]["ref"] for v in a["results"]],LangGraph=[v.key for v in b],BM25=[refs[n] for n in sorted(range(len(refs)),key=lambda n:-scores[n])[:10]])
        assert all(len(set(x))==10 for x in list(ranks.values())[1:])
        out.append(ranks)
    mem.vector_store.client.close()
    mem._telemetry_vector_store.client.close()
    mem.db.connection.close()
    f.db.close()
    return out

if __name__=="__main__":
    print({m:version(m) for m in ["mem0ai","langgraph-checkpoint","qdrant-client","rank-bm25","numpy"]})
    items=load()
    for i,s in enumerate(json.loads(Path("locomo10.json").read_bytes()),1):
        path=root/f"rank-{i}.json"
        batch=[r for r,d,t in items if r["conversation"]==i]
        start=perf_counter()
        rows=run(i,s,batch)
        path.write_text(json.dumps(rows))
        print(i,len(rows),round(perf_counter()-start,2),flush=True)


