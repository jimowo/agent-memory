from compare_v012 import *
from collections import defaultdict
names={"gpt5":"GPT-5","parasail_120b":"GPT-OSS-120B","llama4_maverick":"Llama 4 Maverick","gemma4_31b":"Gemma 4 31B"}
def external(data):
    result={}
    for a in names:
        raw=json.loads((Path(".cache/oss12")/("longmemeval_"+a+".json")).read_bytes())
        rows=[r for r in raw["evaluations"] if "cutoff_results" in r]
        assert len(rows)==len({r["question_id"] for r in rows})==500
        result[a]={}
        for r in rows:
            i=r["question_id"]
            x=data[i]
            assert r["question"]==x["question"].replace("buisiness","business") and str(r["ground_truth_answer"])==str(x["answer"])
            t=r["cutoff_results"]["top_200"]
            assert t["judgment"] in ("PASS","FAIL")
            result[a][i]=(t["generated_answer"],int(t["judgment"]=="PASS"))
    return result
def run():
    data={x["question_id"]:x for x in json.loads(lm.src.read_bytes())}
    ext=external(data)
    directory=work/"mem0"
    directory.mkdir(exist_ok=True)
    file=directory/"grades.jsonl"
    groups=defaultdict(list)
    for a in ext:
        for i,(p,c) in ext[a].items():groups[i,p].append(a)
    def one(key):
        i,p=key
        return dict(id=i,models=groups[key],answer_hash=__import__("hashlib").sha256(p.encode()).hexdigest(),correct=lm.grade(data[i],p,i.endswith("_abs")))
    done={(r["id"],tuple(r["models"])) for r in read(file)}
    print(len(groups),flush=True)
    with patch.object(v,"out",directory),patch.object(lm.api,"Chat",v.Meter),ThreadPoolExecutor(20) as ex,file.open("a") as f:
        pending=[k for k in groups if (k[0],tuple(groups[k])) not in done]
        for n,r in enumerate(ex.map(one,pending),1):
            print(json.dumps(r),file=f,flush=True)
            if n%200==0:print(n,flush=True)
    assert len(read(file))==len(groups)
if __name__=="__main__":run()
