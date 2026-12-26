"""Budgeted, resumable execution for paired, single-variable experiments."""

import json
import math
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from http.client import HTTPException

from .experiment_store import digest, encode


@dataclass(frozen=True)
class Budget:
    calls: int = 380
    tokens: int = 2_000_000
    seconds: int = 3600
    attempts: int = 2


class Pause(RuntimeError):
    pass


class Failed(RuntimeError):
    pass


DEFAULT_BUDGET = Budget()


class Scheduler:
    def __init__(self, path, manifest, budget=DEFAULT_BUDGET):
        if any(type(n) is not int or n < 0 for n in asdict(budget).values()):
            raise ValueError("invalid budget")
        self.lock = threading.Lock()
        self.stop = None
        self.budget = budget
        self.db = sqlite3.connect(path, check_same_thread=False, timeout=10)
        self.db.row_factory = sqlite3.Row
        try:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                self.db.execute(
                    "CREATE TABLE IF NOT EXISTS run(id INTEGER PRIMARY KEY, fingerprint TEXT, started REAL)"
                )
                self.db.execute("""CREATE TABLE IF NOT EXISTS attempts(
                    id INTEGER PRIMARY KEY,job TEXT,kind TEXT,state TEXT,charge INTEGER,elapsed REAL,data TEXT)""")
                fp = digest([manifest, asdict(budget)])
                self.db.execute(
                    "INSERT OR IGNORE INTO run VALUES(1,?,?)", (fp, time.time())
                )
                row = self.db.execute("SELECT * FROM run WHERE id=1").fetchone()
                if row["fingerprint"] != fp:
                    raise ValueError("experiment changed; use a new journal")
                self.deadline = row["started"] + budget.seconds
        except Exception:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def abandon(self, idx):
        """Only after the previous worker stopped. Keep the full uncertain charge."""
        with self.lock, self.db:
            if (
                self.db.execute(
                    "UPDATE attempts SET state='unknown' WHERE id=? AND state='pending'",
                    (idx,),
                ).rowcount
                != 1
            ):
                raise ValueError("not a pending request")

    def reserve(self, job, kind, bound, live):
        with self.lock, self.db:
            self.db.execute("BEGIN IMMEDIATE")
            rows = self.db.execute(
                "SELECT * FROM attempts WHERE job=? ORDER BY id", (job,)
            ).fetchall()
            if self.db.execute(
                "SELECT 1 FROM attempts WHERE state='overrun'"
            ).fetchone():
                raise Pause("previous overrun")
            if rows and rows[-1]["state"] == "done":
                return None, json.loads(rows[-1]["data"])
            if self.stop:
                raise self.stop
            if not live:
                raise Pause("offline cache miss")
            if rows and rows[-1]["state"] == "pending":
                raise Pause("unsettled request")
            if len(rows) >= self.budget.attempts:
                raise Failed("retry limit")
            calls, tokens = self.db.execute(
                "SELECT count(*),coalesce(sum(charge),0) FROM attempts"
            ).fetchone()
            if (
                calls >= self.budget.calls
                or tokens + bound > self.budget.tokens
                or time.time() >= self.deadline
            ):
                self.stop = Pause("budget limit")
                raise self.stop
            idx = self.db.execute(
                "INSERT INTO attempts(job,kind,state,charge) VALUES(?,?,'pending',?)",
                (job, kind, bound),
            ).lastrowid
            return idx, None

    def request(self, kind, payload, post, live):
        job = digest([kind, payload])
        bound = len(encode(payload["messages"]).encode()) + 512 + payload["max_tokens"]
        while True:
            idx, cached = self.reserve(job, kind, bound, live)
            if cached is not None:
                return cached
            start = time.perf_counter()
            state = "failed"
            charge = bound
            data = None
            try:
                result = post(payload)
                ms = round((time.perf_counter() - start) * 1000, 3)
                tokens = result["usage"]["total_tokens"]
                if type(tokens) is not int or tokens <= 0:
                    raise ValueError("missing usage")
                charge = tokens
                c = result["choices"][0]
                answer = (c["message"].get("content") or "").strip()
                if not isinstance(c.get("finish_reason"), str):
                    raise ValueError("missing finish status")
                if kind == "judge" and (
                    c["finish_reason"] != "stop" or answer not in ("0", "1")
                ):
                    raise ValueError("bad judge")
                data = {
                    "text": answer,
                    "finish": c["finish_reason"],
                    "tokens": tokens,
                    "ms": ms,
                }
                state = "done"
            except (
                HTTPException,
                OSError,
                ValueError,
                KeyError,
                IndexError,
                TypeError,
                AttributeError,
            ):
                ms = round((time.perf_counter() - start) * 1000, 3)
            with self.lock, self.db:
                self.db.execute(
                    "UPDATE attempts SET state=?,charge=?,elapsed=?,data=? WHERE id=?",
                    (state, charge, ms, encode(data), idx),
                )
                if charge > bound or time.time() > self.deadline:
                    self.db.execute(
                        "UPDATE attempts SET state='overrun' WHERE id=?", (idx,)
                    )
                    self.stop = Pause("reservation exceeded or deadline")
            if state == "done":
                return data

    def execute(self, groups, worker, workers=8):
        self.stop = None
        rows = []

        def safe(item):
            try:
                return worker(item)
            except (Pause, Failed) as e:
                with self.lock:
                    if not self.stop:
                        self.stop = e
                return None

        with ThreadPoolExecutor(workers) as pool:
            for group in groups:
                rows.extend(pool.map(safe, group))
                if self.stop:
                    break
        if self.stop:
            return {
                "status": "paused" if isinstance(self.stop, Pause) else "failed",
                "reason": str(self.stop),
                "selected": "base",
                "winner": None,
            }
        return {"status": "complete", "rows": rows}


def metrics(rows, arm):
    a = [r[arm] for r in rows]
    elapsed = sorted(x["ms"] for x in a)
    return {
        "n": len(rows),
        "correct": sum(x["score"] for x in a),
        "wrong": sum(x["wrong"] for x in a),
        "refused": sum(x["refused"] for x in a),
        "tokens": sum(x["tokens"] for x in a),
        "invalid": sum(x["invalid"] for x in a),
        "p95_ms": elapsed[math.ceil(0.95 * len(a)) - 1],
        "index_delta": 0,
        "changed": sum(r[arm]["changed"] for r in rows),
        "lost": [r["id"] for r in rows if r["base"]["score"] > r[arm]["score"]],
        "gained": [r["id"] for r in rows if r["base"]["score"] < r[arm]["score"]],
        "new_wrong": [
            r["id"] for r in rows if r[arm]["wrong"] and not r["base"]["wrong"]
        ],
        "new_refused": [
            r["id"]
            for r in rows
            if r[arm]["refused"] and not r[arm]["score"] and not r["base"]["refused"]
        ],
    }


def select(rows, arms, expected):
    fallback = {"status": "incomplete", "winner": None, "selected": "base"}
    if (
        not expected
        or len(rows) != len(expected)
        or {r["id"] for r in rows} != set(expected)
        or len(set(expected)) != len(expected)
    ):
        return fallback
    if any(
        k not in r
        or not isinstance(r[k], dict)
        or not {"changed", "refused", "invalid", "wrong", "score"} <= r[k].keys()
        or r[k]["score"] not in (0, 1)
        or sum(int(r[k][field]) for field in ("score", "wrong", "refused", "invalid"))
        != 1
        or any(
            not isinstance(r[k].get(v), (int, float))
            or not math.isfinite(r[k][v])
            or r[k][v] <= 0
            for v in ("tokens", "ms")
        )
        for r in rows
        for k in arms
    ):
        return fallback
    m = {a: metrics(rows, a) for a in arms}

    def vector(x):
        return -x["correct"], x["wrong"], x["tokens"], x["p95_ms"], x["index_delta"]

    eligible = []
    for arm, x in m.items():
        violations = [k for k in ("lost", "new_wrong", "new_refused") if x[k]]
        if x["tokens"] * 100 > m["base"]["tokens"] * 105:
            violations.append("tokens")
        if x["invalid"] > m["base"]["invalid"]:
            violations.append("invalid")
        x["violations"] = violations
        if not violations:
            eligible.append(arm)

    def dominates(a, b):
        va, vb = vector(m[a]), vector(m[b])
        return va != vb and all(i <= j for i, j in zip(va, vb, strict=True))

    front = [a for a in eligible if not any(dominates(b, a) for b in eligible)]
    best = min(front, key=lambda a: (vector(m[a]), a != "base", a))
    return {
        "status": "complete",
        "metrics": m,
        "front": front,
        "winner": best,
        "selected": "base",
        "promotion": False,
    }
