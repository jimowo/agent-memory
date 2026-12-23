from lme_v011 import *
from pathlib import Path
import shutil,hashlib
snap=out/"hybrid_frozen"
audit=out/"audit"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def validate():
    lm.validate()
    for k,h in json.loads((snap/"sha256.json").read_bytes()).items():
        assert sha(k)==h,k
        if k!=lm.src.as_posix():assert sha(snap/k)==h,k
def freeze():
    lm.validate()
    files=json.loads((out/"manifest.json").read_bytes())
    for k,h in files.items():assert sha(k)==h,k
    deps=list(json.loads((lm.frozen/"manifest.json").read_bytes()))
    for name in [n for n in deps if n.endswith(".py")]+["longmem_rc.py","lme_graph.py","lme_coverage.py","memo_siliconflow.py","full_sf.py","cached_sf.py","report_lme.py","v011/manifest.json","v011/REPORT.md","v011/SUMMARY.md","v010/closerouter/rc2_frozen/manifest.json"]:
        files[name]=sha(name)
    snap.mkdir()
    for k in files:
        if k==lm.src.as_posix():continue
        p=snap/k
        p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(k,p)
    (snap/"sha256.json").write_text(json.dumps(files,indent=2))
    validate()
    print("Verified",len(files))
if __name__=="__main__":
    if snap.exists():validate()
    else:freeze()
