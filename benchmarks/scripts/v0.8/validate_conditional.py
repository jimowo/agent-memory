from conditional_v08 import root,refusal,modes
import json
from collections import Counter

def validate():
    pos,neg=[json.loads((root/name).read_bytes()) for name in ("pilot.json","neg.json")]
    assert len(pos)==len({(r["i"],r["mode"]) for r in pos})==147
    assert len(neg)==len({(r["conversation"],r["question"]) for r in neg})==50
    assert all(r["flag"] in ("C","N","X") for r in pos+neg)
    passed=True
    for m in [*modes,"all","refusal","interference"]:
        rows=[j for j in pos if m in (j["mode"],j["group"],"all")]
        old=sum(j["grades"]["baseline"][0] for j in rows)
        now=sum(j["frozen"] for j in rows)
        panel=[sum(j["panel"][a][0] for j in rows) for a in ("baseline","retry","both")]
        new=sum(j["score"] for j in rows)
        print(m,len(rows),old,now,panel,new,"refuse",sum(refusal(j["prediction"]) for j in rows))
        if m in modes:
            assert len(rows)==49
            passed &= now>=old and new>=panel[0]
    print(Counter(r["flag"] for r in pos),[sum(j[k] for j in pos) for k in ("filtered","fallback","retried")])
    print("new errors",[(j["i"],j["mode"]) for j in pos if not j["score"] and not refusal(j["prediction"]) and (j["panel"]["baseline"][0] or refusal(j["answers"]["baseline"]))])
    print("regressed",[(j["i"],j["mode"]) for j in pos if not j["score"] and j["panel"]["baseline"][0]])
    old,new=[sum(not refusal(j[k]) for j in neg) for k in ("baseline","prediction")]
    print("negative",old,new,Counter((refusal(j["baseline"]),refusal(j["prediction"])) for j in neg))
    return passed and new<=old
if __name__=="__main__": print("gate",validate())
