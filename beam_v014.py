"""BEAM 100K end-of-history probes. Keep only roles, utterances and dates in the index."""
from lock_v013 import *
from compare_v012 import h,protected,guard,gate,cv,competition,filtering
from lme_graph import retrieve,ProcessPoolExecutor
import ast
beam=Path("v014/beam")
categories=["event_ordering","multi_session_reasoning","temporal_reasoning","preference_following","abstention"]
def dataset():
    file=Path(".cache/beam100.parquet")
    assert sha(file)=="c0519be25907005ba873c927c50877471d550873039d96c041554d0075a78ace"
    sys.path.insert(0,".cache/beamdeps")
    import duckdb
    items=duckdb.sql("select conversation_id,chat,probing_questions from '.cache/beam100.parquet' order by conversation_id").fetchall()
    data={}
    for num,c,raw in items:
        dates=[datetime.datetime.strptime(s[0]["time_anchor"],"%B-%d-%Y").strftime("%Y/%m/%d (%a) 12:00") for s in c]
        chats=[[dict(role=t["role"],content=re.sub(r"\s*->->\s*[\d,]+\s*$","",t["content"])) for t in s] for s in c]
        probes=ast.literal_eval(raw)
        for cat in categories:
            for j,item in enumerate(probes[cat]):
                i=f"{num}-{cat}-{j}"
                data[i]=dict(question_id=i,question=item["question"],question_type=cat,question_date=dates[-1],
                  haystack_dates=dates,haystack_sessions=chats,rubric=item["rubric"])
    assert len(data)==200
    return data

def build():
    lock()
    beam.mkdir(exist_ok=True,parents=True)
    data=dataset()
    file=beam/"graph.jsonl"
    if not file.exists():
        with ProcessPoolExecutor(5) as ex:
            rows=list(ex.map(retrieve,data.values()))
        file.write_text("".join(json.dumps(r)+"\n" for r in rows))
    g={i:r["refs"] for i,r in index(file).items()}
    assert g.keys()==data.keys()
    with patch.object(h,"inputs",lambda:(data,g)),patch.object(h,"out",beam):
        h.build()
        old=index(beam/"hybrid.jsonl")
        def rerank(i):
            x=data[i]
            pool=protected(g[i],old[i]["dense"])
            return dict(id=i,order=rank(x["question"],lm.history(x),pool))
        checkpoint(beam/"ranks.jsonl",data,rerank,8)
if __name__=="__main__":build()
