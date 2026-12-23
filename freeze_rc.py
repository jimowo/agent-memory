from remaining_cr import *
from hashlib import sha256
from shutil import copyfile
dst=root/"rc_frozen"
def freeze():
    dst.mkdir(exist_ok=False)
    rc={r['id']:r for r in map(json.loads,(root/'selective/recovery/run.jsonl').read_bytes().splitlines())}
    assert len(rows)==len(scores)==len(rc)==1979
    out=[]
    for r in rows:
        i=r["id"];s=scores[i];d=rc[i]["decision"]
        restored=d!=s["decision"]
        if restored:assert d['answer']==r['answers']['v09'] and s["decision"]["status"]=="INSUFFICIENT"
        states={k:v["v09" if restored else "selective"] for k,v in s["states"].items()}
        out.append(dict(id=i,question=r['question'],decision=d,states=states,refs=r['refs'],trace=r['trace'],state=r['state'],notes=r['notes']))
    assert Counter((x["id"][0],x["states"]["strict"]) for x in out)=={("P","C"):1104,("P","R"):138,("P","W"):291,("N","R"):400,("N","W"):46}
    assert sum(x["id"][0]=="N" and x["states"]["credit"]=="W" for x in out)==47
    (dst/"baseline.jsonl").write_text("".join(json.dumps(x)+"\n" for x in out))
    for p in [root/'selective/recovery/labels.txt',root/'selective/recovery/REPORT.md',*map(Path,['recover_cr.py','selective_cr.py','reader_v010.py','temporal_v09.py','conditional_v08.py','regression_cr.py','run_recovery_cr.py'])]:
        copyfile(p,dst/p.name)
    files=[*dst.iterdir(),Path('locomo10.json'),Path('full_results.json'),Path('v010/inputs.json')]
    (dst/'manifest.json').write_text(json.dumps({p.as_posix():sha256(p.read_bytes()).hexdigest() for p in files},indent=2))
if __name__=="__main__":freeze()
