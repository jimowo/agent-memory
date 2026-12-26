import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from memo_field import Field, invoke

from . import memory030
from .experiment_store import digest, hypothesis, journal


def spec(**overrides):
    args = {k: digest(k) for k in ("code", "inputs", "protocol", "evidence")}
    args.update(overrides)
    return hypothesis("ranking", "task_adaptive", {"tail": 4, "trim": 2}, **args)


def reject(store, s):
    return store.record(
        s,
        source="v029",
        source_hash=digest("summary"),
        decision="reject",
        failures=["new_wrong"],
        losses=["lme:76"],
        gains=["beam:12-preference_following-0"],
        budget={"calls": 12},
    )


class ExperimentMemory(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "experiments"

    def test_reopen_and_filter(self):
        with journal(self.path) as store:
            parent = reject(store, spec())
        with journal(self.path) as store:
            self.assertEqual(parent, reject(store, spec()))
            same = hypothesis(
                "ranking",
                "task_adaptive",
                {"trim": 2, "tail": 4},
                **{k: digest(k) for k in ("code", "inputs", "protocol", "evidence")},
            )
            blocked = store.propose(same, parent)
            self.assertEqual(blocked["decision"], "blocked_duplicate")
            self.assertEqual(blocked["parent"], parent)
            self.assertEqual(
                store.propose(spec(protocol=digest(2)), parent, "code")["decision"],
                "blocked_duplicate",
            )
            for field in ("code", "evidence", "inputs"):
                changed = spec(**{field: digest("v2")})
                self.assertEqual(
                    store.propose(changed, parent)["decision"], "needs_change_reason"
                )
                child = store.propose(changed, parent, field)
                self.assertEqual(child["decision"], "proposed")
                self.assertEqual(child["losses"], ["lme:76"])
                self.assertFalse(child["promotion"])
            self.assertEqual(len(store.history(component="other")), 0)
            self.assertEqual(
                len(store.history(failure="new_wrong", strategy=same["strategy"])),
                len(store.history()),
            )

    def test_tamper_and_partial(self):
        with journal(self.path) as store:
            with self.assertRaises(ValueError):
                store.propose(spec(), digest("missing"))
            with self.assertRaises(ValueError):
                reject(store, dict(spec(), answer="raw"))
            parent = reject(store, spec())
            store.db.execute("UPDATE rsi_reports SET payload='{}'")
            store.db.commit()
            with self.assertRaises(ValueError):
                store.propose(spec(), parent)

    def test_cross_branch_deletion(self):
        with journal(self.path) as store:
            p = reject(store, spec())
            q = reject(store, dict(spec(), strategy=digest("different")))
            child = store.propose(spec(), q)
            self.assertIn(p, child["matches"])
            store.propose(spec(), child["id"])
            store.forget(p)
            self.assertEqual([r["id"] for r in store.history()], [q])

    def test_user_cannot_read_experiment(self):
        with journal(self.path) as store:
            reject(store, spec())
        db = self.path / "history.sqlite"
        with self.assertRaises(ValueError):
            Field(db, "dev", "same")
        user = Field(self.path.parent / "user.sqlite", "dev", "same")
        self.addCleanup(user.db.close)
        user.remember("private user record")
        self.assertFalse(
            invoke(user, "recall", {"query": "task_adaptive new_wrong"})["hits"]
        )
        self.assertNotIn(
            "rsi_reports",
            {r[0] for r in user.db.execute("SELECT name FROM sqlite_master")},
        )
        with journal(self.path) as store:
            self.assertNotIn("private user record", json.dumps(store.history()))

    def test_reverse_open(self):
        self.path.mkdir(mode=0o700)
        db = self.path / "history.sqlite"
        user = Field(db, "dev", "same")
        user.remember("private")
        user.db.close()
        with self.assertRaises(ValueError), journal(self.path):
            pass
        con = sqlite3.connect(db)
        self.addCleanup(con.close)
        self.assertEqual(con.execute("SELECT count(*) FROM memories").fetchone()[0], 1)
        self.assertEqual(con.execute("pragma application_id").fetchone()[0], 0)

    def test_replay(self):
        reports = self.path.parent / "raw"
        ids = memory030.archive(self.path, reports)
        before = memory030.plan(self.path, reports)
        self.assertEqual(ids, memory030.archive(self.path, reports))
        self.assertEqual(before, memory030.plan(self.path, reports))
        self.assertEqual((len(before["losses"]), len(before["gains"])), (11, 6))
        self.assertEqual(len(before["rejected"]), 4)
        with journal(self.path) as store:
            self.assertEqual(len(store.history()), 10)
        next(reports.glob("*.json")).write_text("changed", encoding="utf8")
        with self.assertRaises(ValueError):
            memory030.plan(self.path, reports)

    def test_missing_parent_and_stale_rejection(self):
        with journal(self.path) as store:
            first = reject(store, spec())
            newer = reject(store, spec(inputs=digest("v2")))
            self.assertEqual(
                store.propose(spec(), newer, "inputs")["decision"], "blocked_duplicate"
            )
            store.forget(first)
            with self.assertRaises(ValueError):
                store.propose(spec(), first)
            self.assertEqual([r["id"] for r in store.history()], [newer])
