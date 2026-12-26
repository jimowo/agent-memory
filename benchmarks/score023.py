"""Offline scoring for the pre-registered RC22 blind run."""

import hashlib
import json
import re
import string
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path

from .blind023 import BASE, MODES, read
from .locks023 import closure
from .trials023 import array, tasks

OUT = Path("benchmarks/results/v023")


def norm(text):
    lower = text.lower().translate(str.maketrans("", "", string.punctuation))
    return re.sub(r"\b(a|an|the)\b", " ", lower).split()


def score(answer, gold):
    if not answer.strip():
        return 0, 0.0
    a, b = norm(answer), norm(gold)
    if a == b:
        return 1, 1.0
    if " ".join(a) in {"yes", "no", "noanswer"} or " ".join(b) in {
        "yes",
        "no",
        "noanswer",
    }:
        return 0, 0.0
    overlap = sum((Counter(a) & Counter(b)).values())
    return 0, round(2 * overlap / (len(a) + len(b)), 6)


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def pins(answer):
    result = []
    for line in array(answer):
        m = re.fullmatch(
            r"([a-zA-Z0-9][a-zA-Z0-9_.-]*)==([a-zA-Z0-9][a-zA-Z0-9_.!+-]*)",
            line.strip(),
        )
        if not m:
            return []
        result.append(re.sub(r"[-_.]+", "-", m[1].lower()) + "==" + m[2])
    return sorted(result)


def verify(env, uid, mode, lines):
    # Only literal validated pins reach pip. No installation or remote resolution.
    path = BASE / "locks" / mode / (uid + ".txt")
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf8")
    python = sys.executable if env == "base" else ".cache/compare/Scripts/python.exe"
    proc = subprocess.run(
        [
            sys.executable,
            "-I",
            "-m",
            "pip",
            "--isolated",
            "--disable-pip-version-check",
            "--python",
            python,
            "install",
            "--dry-run",
            "--no-index",
            "--no-cache-dir",
            "-r",
            str(path),
        ],
        check=False,
        capture_output=True,
        timeout=60,
    )
    path.with_suffix(".log").write_bytes(proc.stdout + proc.stderr)
    return proc.returncode == 0


def agent_scores(uid, docs, results):
    env, root = uid.split("_", 1)
    packages = load(BASE / (env + ".json"))
    expected = closure(packages, root)
    names = {p.split("==")[0] for p in expected}
    gold = {i for i, s in enumerate(docs) if s.split()[0] in names}
    row = {"id": uid, "packages": len(names), "facts": len(gold)}
    for mode in MODES:
        trial = results[mode]
        got = pins(trial["answer"])
        exact = got == expected
        passed = verify(env, uid, mode, got) if exact else None
        row[mode] = {
            "empty_plan": int(trial.get("empty_plan", False)),
            "empty_answer": int(not trial["answer"]),
            "first": int(gold <= set(trial["first"])),
            "all": int(gold <= set(trial["ids"])),
            "hits": len(gold.intersection(trial["ids"])),
            "exact": int(exact),
            "pip": passed,
            "win": int(bool(passed)),
            "missing": len(set(expected) - set(got)),
            "extra": len(set(got) - set(expected)),
        }
    return row


def qa_scores(x, results, full):
    row = {"id": x["id"], "type": x["type"]}
    titles = x["context"]["title"]
    gold = set(x["supporting_facts"]["title"])
    if not gold <= set(titles):
        raise ValueError("unmatched support")
    for mode, trial in {**results, "ask": full}.items():
        win, f1 = score(trial["answer"], x["answer"])
        row[mode] = {"win": win, "f1": f1, "empty_answer": int(not trial["answer"])}
        if mode != "ask":
            row[mode]["all"] = int(gold <= {titles[i] for i in trial["ids"]})
    return row


def summary(rows, modes):
    overall = {}
    for mode in modes:
        overall[mode] = {
            k: round(sum(r[mode][k] for r in rows), 5)
            for k in rows[0][mode]
            if k != "pip"
        }
        if "all" in rows[0][mode]:
            overall[mode]["won_with_all"] = sum(
                r[mode]["win"] * r[mode]["all"] for r in rows
            )
    paired = {}
    for a, b in combinations(modes, 2):
        paired[a + "->" + b] = {
            label: [r["id"] for r in rows if r[b]["win"] - r[a]["win"] == v]
            for label, v in (("gain", 1), ("loss", -1))
        }
        if b != "ask":
            improved = [r for r in rows if r[b]["all"] > r[a]["all"]]
            paired[a + "->" + b].update(
                new_coverage=len(improved),
                converted=sum(r[b]["win"] > r[a]["win"] for r in improved),
            )
    return {"n": len(rows), "totals": overall, "paired": paired}


def main():
    protocol = Path("benchmarks/protocol023.md").read_text(encoding="utf8")
    for name in ("qa.jsonl", "base.json", "compare.json"):
        if (
            hashlib.sha256((BASE / name).read_bytes()).hexdigest().upper()
            not in protocol
        ):
            raise ValueError("unexpected snapshot " + name)
    jobs = list(tasks())
    qa = read(BASE / "qa.jsonl")
    files = {
        uid: load(BASE / "trials" / (uid + ".json"))
        for uid in [x["id"] for x in qa] + [t[0] for t in jobs]
    }
    full = {x["id"]: load(BASE / "full" / (x["id"] + ".json")) for x in qa}
    OUT.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        checked = [
            pool.submit(agent_scores, uid, docs, files[uid]) for uid, _, docs in jobs
        ]
        locks = [job.result() for job in checked]
    for key, rows, modes in [
        (
            "qa",
            [qa_scores(x, files[x["id"]], full[x["id"]]) for x in qa],
            (*MODES, "ask"),
        ),
        (
            "locks",
            locks,
            MODES,
        ),
    ]:
        result = summary(rows, modes)
        print(key, result["totals"])
        (OUT / (key + ".json")).write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n"
        )
        (OUT / (key + ".jsonl")).write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf8", newline="\n"
        )


if __name__ == "__main__":
    main()
