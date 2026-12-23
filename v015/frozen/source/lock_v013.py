from ablate_v013 import *
from pathlib import Path
import shutil
p=Path("v014/frozen")
def lock():
    files={}
    for manifest in (dest/"manifest.json",root/"manifest.json",work/"manifest.json"):
        files[manifest.as_posix()]=sha(manifest)
        for k,h in json.loads(manifest.read_bytes()).items():
            assert sha(k)==h,k
            if Path(k).suffix==".py" or k.startswith("v013/ablation/"):files[k]=h
    if not p.exists():
        for k in files:
            target=p/"source"/k
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(k,target)
        for a in ("FP","FTP"):
            with (p/(a+".jsonl")).open("w") as f:
                for r in read(dest/"paired.jsonl"):print(json.dumps(dict(id=r["id"],**r[a])),file=f)
        (p/"sha256.json").write_text(json.dumps({f.relative_to(p).as_posix():sha(f) for f in p.rglob("*") if f.is_file()},indent=2))
    for k,h in json.loads((p/"sha256.json").read_bytes()).items():assert sha(p/k)==h
    for k,h in files.items():assert sha(p/"source"/k)==h
if __name__=="__main__":lock()
