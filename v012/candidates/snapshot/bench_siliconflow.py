"""Run a bounded LoCoMo pilot, using only the first conversation."""
import argparse
from time import perf_counter
from hashlib import sha256
import json
import math
import re
from pathlib import Path
from statistics import mean
from memo_field import Field
from memo_siliconflow import EMBED, RANK
from cached_sf import Cached as Client
from graph import event_day


def vectors(client, texts):
    out = []
    for i in range(0,len(texts),8):
        batch = texts[i:i+8]
        result = client.post("/v1/embeddings",dict(model=EMBED,input=batch))
        data = sorted(result["data"],key=lambda x:x["index"])
        if [x["index"] for x in data]!=list(range(len(batch))):
            raise ValueError("Bad embedding indices")
        for row in data:
            v = row["embedding"]
            norm = math.hypot(*v)
            if not norm or not math.isfinite(norm):
                raise ValueError("Invalid vector")
            out.append([n/norm for n in v])
    return out


def pilot(sample, client, limit=10, output=None, graph_only=False):
    rows = []
    categories = []
    f = Field(":memory:","public","pilot")
    docs = {}
    try:
        for session,turns in sample["conversation"].items():
            if not re.fullmatch(r"session_\d+",session):
                continue
            day = event_day(sample["conversation"].get(session+"_date_time",""),"1970-01-01")
            for t in turns:
                ref = t["dia_id"]
                docs[ref] = t["speaker"]+": "+t["text"]
                f.remember(docs[ref],key=f"turnid{len(docs)}",source=ref,session=session,reference_date=day)
        qa = []
        for item in sample["qa"]:
            gold = set(re.findall(r"D\d+:\d+"," ".join(item["evidence"])))
            if int(item["category"])!=5 and gold and gold<=docs.keys():
                categories.append(int(item["category"]))
                qa.append((item["question"],gold))
        qa = qa[:limit]
        if not qa:
            raise ValueError("No valid questions")
        count = math.ceil(len(docs)/8)+math.ceil(len(qa)/8)+len(qa)
        if graph_only:
            count = len(qa)
        print("Turns, questions, planned requests:",len(docs),len(qa),count,flush=True)
        if not client:
            return
        if client.path is not None and count>client.remaining:
            raise ValueError("Request cap exceeded")
        if graph_only:
            index_end = query_end = 0
            qv = [None] * len(qa)
            scores = {"Graph": [], "Graph+Rerank": []}
        else:
            dv = vectors(client,list(docs.values()))
            index_end = len(client.calls)
            qv = vectors(client,["Instruct: Retrieve conversation evidence that answers the question.\nQuery: "+q for q,_ in qa])
            query_end = len(client.calls)
            scores = {m:[] for m in ("Graph","Dense","RRF","RRF+Rerank")}
        for i,((q,gold),v) in enumerate(zip(qa,qv,strict=True)):
            start = perf_counter()
            graph = [h["source"] for h in f.recall(q,limit=10)["hits"]]
            graph_ms = 1000*(perf_counter()-start)
            pool = [h["source"] for h in f.recall(q,limit=50)["hits"]]
            if graph_only:
                fused = pool[:30]
            else:
                sim = {ref:sum(x*y for x,y in zip(v,vec,strict=True)) for ref,vec in zip(docs,dv,strict=True)}
                dense = sorted(sim,key=sim.get,reverse=True)[:50]
                weights = {}
                for route in (pool,dense):
                    for rank,ref in enumerate(route,1):
                        weights[ref] = weights.get(ref,0)+1/(60+rank)
                fused = sorted(weights,key=weights.get,reverse=True)[:30]
            response = client.post("/v1/rerank",dict(model=RANK,query=q,documents=[docs[r] for r in fused],top_n=len(fused)))
            order = [r["index"] for r in sorted(response["results"],key=lambda r:-r["relevance_score"])]
            if sorted(order)!=list(range(len(fused))):
                raise ValueError("Invalid rerank indices")
            ranked = [fused[n] for n in order]
            row = dict(question=q, category=categories[i], gold=sorted(gold),
                       Graph=graph, graph_ms=graph_ms)
            if graph_only:
                row.update(Graph30=fused, GraphRerank=ranked)
                routes = (graph, ranked)
            else:
                row.update(Dense=dense[:30], RRF=fused, Rerank=ranked)
                routes = (graph, dense, fused, ranked)
            rows.append(row)
            for name,refs in zip(scores,routes,strict=True):
                scores[name].append([bool(gold.intersection(refs[:k])) for k in (1,5,10)]+[len(gold.intersection(refs[:5]))/len(gold)])
            print("Completed",i+1,flush=True)
        print("Mode Hit@1 Hit@5 Hit@10 Recall@5 (%)")
        for name,values in scores.items():
            print(name,*[round(mean(col)*100,2) for col in zip(*values)])
        if output:
            stages = {}
            for name,calls in (("index",client.calls[:index_end]),
                               ("query",client.calls[index_end:query_end]),
                               ("rerank",client.calls[query_end:])):
                if not calls:
                    continue
                times = sorted(ms for ms,_ in calls)
                stages[name] = dict(requests=len(times),tokens=sum(t or 0 for _,t in calls),
                                    missing=sum(t is None for _,t in calls),
                                    p50_ms=times[math.ceil(.5*len(times))-1],
                                    p95_ms=times[math.ceil(.95*len(times))-1])
            report = dict(sample_sha256=sha256(json.dumps(sample,sort_keys=True).encode()).hexdigest(),
                          embedding=None if graph_only else EMBED,reranker=RANK,dimension=None if graph_only else len(dv[0]),stages=stages,rows=rows)
            output.write_text(json.dumps(report,indent=2),encoding="utf8")
        return scores
    finally:
        f.db.close()


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=Path("locomo10.json"))
    p.add_argument("--key-file",type=Path,default=Path.home()/"Downloads"/"siliconflow-api-key-1797822584035.txt")
    p.add_argument("--execute",action="store_true")
    p.add_argument("--limit",type=int,default=10)
    p.add_argument("--max-requests",type=int,default=100)
    p.add_argument("--output",type=Path)
    p.add_argument("--replay",action="store_true",help="Use cached responses only")
    p.add_argument("--graph-only", action="store_true", help="Rerank Graph top 30 without embeddings")
    a = p.parse_args()
    if a.limit<1:
        p.error("limit must be positive")
    client = Client(a.key_file,a.max_requests) if a.execute else None
    if a.replay:
        client = Client(None,0)

    try:
        pilot(json.loads(a.data.read_text(encoding="utf-8-sig"))[0],client,a.limit,a.output,a.graph_only)
    finally:
        if client:
            print("New API tokens:",sum(t for t in client.tokens if t is not None),"missing usage:",client.tokens.count(None))


