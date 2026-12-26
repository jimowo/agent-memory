"""Opt-in QA provenance. No prompts, memory text or answers in persisted traces."""

import json
from time import perf_counter

SCHEMA = """
CREATE TABLE IF NOT EXISTS qa_traces(
 call TEXT PRIMARY KEY REFERENCES calls(id) ON DELETE CASCADE, report TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS qa_trace_refs(
 mid INTEGER REFERENCES memories(id) ON DELETE CASCADE,
 call TEXT REFERENCES qa_traces(call) ON DELETE CASCADE, PRIMARY KEY(mid,call));
CREATE INDEX IF NOT EXISTS qa_trace_by_call ON qa_trace_refs(call);
CREATE TRIGGER IF NOT EXISTS forget_qa_trace BEFORE DELETE ON memories BEGIN
 DELETE FROM qa_traces WHERE call IN (SELECT call FROM qa_trace_refs WHERE mid=OLD.id);
END;
"""


class Tagged(dict):
    """Keep the original wire representation when readers renumber or strip keys."""

    def __init__(self, data, refs):
        super().__init__(data)
        self.refs = tuple(refs)


def references(data):
    if isinstance(data, Tagged):
        return data.refs
    # Only inspect structured record keys. Never infer provenance from body text.
    return [
        k
        for name in (
            "evidence",
            "excerpts",
            "original",
            "new",
            "conversation",
            "dialogue",
            "history",
            "already_seen",
            "residual",
            "records",
            "facts",
        )
        if name in data
        for k in data[name]
    ]


class Tracker:
    def __init__(self, ids):
        self.ids = ids
        self.phase = "ars"
        self.requests = []
        self.start = perf_counter()

    def record(self, data, judge, choice, tokens, elapsed):
        reason = choice.get("finish_reason")
        if reason not in ("stop", "length", "content_filter", "tool_calls"):
            reason = "other"
        self.requests.append(
            {
                "stage": self.phase,
                "judge": bool(judge),
                "ids": [self.ids[k] for k in references(data)],
                "finish": reason,
                "tokens": tokens,
                "ms": round(elapsed * 1000, 3),
            }
        )

    def persist(self, field, result, stages, rows, at, kind, visible):
        call = result["call_id"]
        ranks = {
            k: [self.ids[key] for key in stages.get(k, ())]
            for k in (
                "graph",
                "dense",
                "pool",
                "reranked",
                "ranking",
                "initial",
                "ars_extra",
                "liteftp_extra",
            )
        }
        ranks.update(evidence=result["evidence"], citations=result["citations"])
        ranks["injected"] = list(
            dict.fromkeys(mid for req in self.requests for mid in req["ids"])
        )
        refs = {mid for mids in ranks.values() for mid in mids}
        report = {
            "schema": 1,
            "call_id": call,
            "empty": not rows,
            "refused": result["refused"],
            "stages": ranks,
            "requests": self.requests,
            "usage": result["usage"],
            "elapsed_ms": round((perf_counter() - self.start) * 1000, 3),
        }
        with field.db as db:
            db.execute("BEGIN IMMEDIATE")
            if rows != visible(field, at, kind):
                raise ValueError("memory changed during ask, retry")
            db.execute("INSERT INTO qa_traces VALUES(?,?)", (call, json.dumps(report)))
            db.executemany(
                "INSERT INTO qa_trace_refs VALUES(?,?)",
                [(mid, call) for mid in sorted(refs)],
            )
        result["tracking"] = report
        return result
