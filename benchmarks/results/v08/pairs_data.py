import json
from pathlib import Path
d={(j["i"],j["mode"]):j for j in map(json.loads,Path("v07/answers.jsonl").read_bytes().splitlines())}
docs=[{t["dia_id"]:t["text"] for s,v in a["conversation"].items() if s+"_date_time" in a["conversation"] for t in v} for a in json.loads(Path("locomo10.json").read_bytes())]
pairs={}
for i in range(1,1534):
 a,b=d[i,"GraphRerank"],d[i,"Rerank"]
 if a["correct"]==b["correct"]:continue
 w,l=(a,b) if a["correct"] else (b,a)
 pairs[i]=(w,l)
 if __name__=="__main__":
  print(i, ''.join(str(len(set(t["refs"])&set(w["gold"]))) for t in (w,l))+str(len(w["gold"])),w["question"],'|',w['reference'],'|',w["prediction"][:75],'|',l["prediction"][:75].replace("insufficient information","?"))
