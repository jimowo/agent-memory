"""Measure end-to-end Python API calls on a disposable on-disk database."""
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from pathlib import Path
from memo_field import Field


def measure(label, count, fn):
    times = []
    for i in range(count):
        start = perf_counter_ns()
        fn(i)
        times.append((perf_counter_ns()-start)/1e6)
    times.sort()
    print(label, count, "p50/p95 ms", *(round(times[int(count*q)-1],3) for q in (.50,.95)),flush=True)


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        f = Field(Path(temp)/"bench.sqlite","bench","a2")
        try:
            measure("write",10000,lambda i:f.remember(f"昇腾 vLLM 部署 node{i} group{i%100}",f"host{i}"))
            for prefix,n in [("node",10000),("group",100),("昇腾",1)]:
                def query(i):
                    return f.recall(prefix+str(i*37%n) if n>1 else prefix)
                assert len(query(0)["hits"])==min(5,10000//n)
                measure(prefix,200,query)
        finally:
            f.db.close()
