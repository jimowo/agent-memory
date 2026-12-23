"""Five paired LoCoMo runs. Offline unless --execute is supplied."""
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from bench_siliconflow import pilot
from cached_sf import Cached
from memo_siliconflow import usage_tokens

root = Path(".cache/full")
ledger = root / "usage"
lock = threading.Lock()
key = Path.home()/"Downloads"/"siliconflow-api-key-1797822584035.txt"
price = 0.14 / 1_000_000


class Metered(Cached):
    def reserve(self, data):
        global spent
        # Pessimistically charge uncertain attempts, including retries.
        texts = data.get("input") or [data["query"] + t for t in data["documents"]]
        bound = sum(len(t.encode()) + 512 for t in texts)
        with lock:
            if (spent + bound)*price > 15:
                raise RuntimeError("Budget guard")
            spent += bound
            with ledger.open("a") as f:
                print(bound,file=f)
        return bound

    def settle(self, bound, result):
        global spent
        tokens = usage_tokens(result)
        if tokens is not None:
            with lock:
                spent += tokens-bound
                with ledger.open("a") as f:
                    print(tokens-bound,file=f)


def run(pair):
    i,sample = pair
    for graph in (False,True):
        client = Metered(key if "--execute" in sys.argv else None,1000)
        pilot(sample,client,10000,root/f"{i}-{int(graph)}.json",graph)
        print("DONE",i,graph,"estimated new CNY",round(spent*price,5),flush=True)


if __name__=="__main__":
    root.mkdir(exist_ok=True,parents=True)
    spent = sum(map(int,ledger.read_text().split())) if ledger.exists() else 0
    samples = json.loads(Path(".cache/official.json").read_bytes())
    assert len(samples)==10 and sum(len(s["qa"]) for s in samples)==1986
    with ThreadPoolExecutor(6) as executor:
        list(executor.map(run,enumerate(samples)))
