from bench_consistency import *
from shutil import copyfile
dir=dst.parent/"rc2_frozen"
assert len(data)==1979
rc2=list(map(json.loads,(out/"full.jsonl").read_bytes().splitlines()))
assert list(map(run,data))==rc2
dir.mkdir(exist_ok=False)
for p in [out/"full.jsonl",out/"REPORT.md",dst/"baseline.jsonl",*map(Path,['consistency_rc.py','recover_cr.py','selective_cr.py','reader_v010.py','temporal_v09.py','conditional_v08.py','regression_cr.py','qa_v3.py','bench_qa10_v2.py','ablate_v08.py','temporal.py','closerouter.py','memo_field.py','graph.py','retrieval.py','bench_longmemeval.py','qa_dates.py','blind_v08.py','report_consistency.py','bench_consistency.py'])]:
 copyfile(p,dir/p.name)
(dir/'manifest.json').write_text(json.dumps({p.name:sha256(p.read_bytes()).hexdigest() for p in dir.iterdir()},indent=2))
