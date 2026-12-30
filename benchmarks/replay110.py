"""Optional offline trace recovery from the original private five-suite cache.

Observe the first reader answer and the pre-liteFTP answer via transparent
callbacks. Never grade an unobserved answer. No answer text is persisted.
Run as a standalone process (historical replay uses module-local caches).
"""

import argparse
import json
import socket
import threading
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from memo_field import ars, evidence_features

from . import five100 as b
from . import time_five100 as timing
from .inputs110 import (
    MODES,
    OUT,
    SUITES,
    check,
    check_freeze,
    indexed,
    rows,
    write_rows,
)
from .paired_five100 import restore


def offline_only(*a, **kw):
    raise RuntimeError("outbound connection forbidden in replay")


def observe(job, field, root):
    uid = b.ident(job)
    seed = root / "paired/seeds" / (uid + ".json")
    if seed.is_file():
        restore(b.hp.load(seed), field)
    else:
        field.db.execute("DELETE FROM qa_vectors")
        timing.prime(job, field)
    answer, ask = ars.answer, field.ask
    first = []
    trace = {}

    def capture(*a, **kwargs):
        text = answer(*a, **kwargs)
        first.append(text)
        return text

    def record(*a, **kwargs):
        response = ask(*a, **kwargs)
        trace.update(response["trace"])
        trace["visible"] = response["evidence"]
        return response

    with patch.object(ars, "answer", capture), patch.object(field, "ask", record):
        result = b.invoke(job, "default", field)
    stored = b.hp.load(root / "paired/results" / (uid + "_default.json"))
    check(
        all(result[k] == stored[k] for k in ("sources", "calls", "answer")),
        uid + " replay drift",
    )
    check(bool(first) and bool(trace), uid + " missing trace")
    return first[0], trace


def exact_matches(reply, answers):
    """Only an identical string on this question can reuse a frozen label."""
    return [mode for mode in MODES if reply == answers[mode]]


def replay_one(job, root, columns):
    uid = b.ident(job)
    field = b.make_db(job)
    draft, trace = observe(job, field, root)
    answers = {
        m: b.hp.load(root / "paired/results" / (uid + "_" + m + ".json"))["answer"]
        for m in MODES[:-1]
    }
    answers["rc"] = b.hp.load(root / "rc101/3" / (uid + ".json"))["answer"]
    records = {
        r["id"]: {"text": r["body"], "session": r["session"], "date": r["reference"]}
        for r in field.rows(
            "SELECT m.id,m.body,m.session,e.reference FROM memories m JOIN events e ON e.mid=m.id"
        )
    }

    def ids(keys):
        return list(dict.fromkeys(trace["ids"][k] for k in keys))

    prefix = ids(trace["initial"])
    prior = ids(trace["initial"] + trace["ars"]["extra"])
    visible = set(trace["visible"])
    check(set(prefix) <= set(prior) <= visible, uid + " invalid trace nesting")

    def features(keys, text):
        vector = evidence_features(job["q"], [records[k] for k in keys], text)
        check(sorted(vector) == columns, uid + " feature schema drift")
        return [vector[key] for key in columns]

    return {
        "id": uid,
        "depth": len(prefix),
        "ars_added": len(prior) - len(prefix),
        "liteftp_added": len(visible - set(prior)),
        "scanned": bool(trace["scan"]),
        "residual_added": len(set(ids(trace["extra"])) - set(prior)),
        "initial_matches": exact_matches(draft, answers),
        "prior_matches": exact_matches(trace["prior"], answers),
        "ars_changed": draft != trace["prior"],
        "liteftp_changed": trace["prior"] != answers["default"],
        "initial": features(prefix, draft),
        "prior": features(prior, trace["prior"]),
    }


def replay(root, columns):
    check(
        (root / "sf").is_dir() and (root / "closerouter").is_dir(),
        "private response caches required",
    )
    with ExitStack() as stack:
        stack.enter_context(patch.object(socket.socket, "connect", offline_only))
        stack.enter_context(patch.object(socket.socket, "connect_ex", offline_only))
        stack.enter_context(patch.object(socket, "getaddrinfo", offline_only))
        for module in (timing, b):
            stack.enter_context(patch.object(module, "LIVE", False))
            stack.enter_context(patch.object(module, "ROOT", root))
        local = threading.local()
        stack.enter_context(patch.object(b, "LOCAL", local))
        stack.enter_context(patch.object(b, "SNAPSHOTS", {}))
        jobs = [j for j in b.hp.load(root / "jobs.json") if j["name"] in SUITES]
        try:
            for i, job in enumerate(jobs, 1):
                yield replay_one(job, root, columns)
                if i % 100 == 0:
                    print(f"Checked {i}/{len(jobs)} cached default traces", flush=True)
        finally:
            if hasattr(local, "field"):
                local.field.db.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--cache",
        type=Path,
        required=True,
        help="private .cache directory containing five100",
    )
    p.add_argument(
        "--export",
        action="store_true",
        help="export numeric traces instead of verifying",
    )
    args = p.parse_args()
    check_freeze()
    cols = json.loads((OUT / "columns.json").read_bytes())["columns"]
    cases = indexed(replay(args.cache.resolve() / "five100", cols))
    check(
        cases.keys() == indexed(rows(OUT / "features.jsonl")).keys(), "trace IDs differ"
    )
    result = [cases[k] for k in sorted(cases)]
    path = OUT / "traces.jsonl"
    if args.export:
        write_rows(path, result)
    else:
        check(result == list(rows(path)), "trace replay mismatch")
    print(len(result), "default traces verified without model requests")
