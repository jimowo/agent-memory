"""Freeze costs from returned model usage, including retries in this run."""
import json
from pathlib import Path
from collections import Counter
models=["Qwen/Qwen3.5-35B-A3B","deepseek-ai/DeepSeek-V3.2"]
prices=[(0.4,3.2),(4,6)]
root=Path("v010")
start=(root/"inputs.json").stat().st_mtime
end=max((root/(s+".jsonl")).stat().st_mtime for s in ("positive","negative"))
totals={m:Counter() for m in models}
for f in Path(".cache/qa").iterdir():
    if not f.is_file() or f.suffix or not start<=f.stat().st_mtime<=end:continue
    response=json.loads(f.read_bytes())[0]
    usage=response["usage"]
    totals[response["model"]].update(requests=1,prompt=usage["prompt_tokens"],completion=usage["completion_tokens"])
for m,(a,b) in zip(models,prices):
    t=totals[m]
    t["yuan"]=(a*t["prompt"]+b*t["completion"])/1e6
print(totals)
(root/"usage.json").write_text(json.dumps(totals,indent=2))
