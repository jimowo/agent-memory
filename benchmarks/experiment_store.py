"""Private, offline RSI journal. Stores structured summaries, never Field documents."""

import hashlib
import json
import os
import re
import sqlite3
import subprocess
from contextlib import closing, contextmanager
from pathlib import Path

APP = 0x52534930
ROOT = Path(__file__).resolve().parents[1] / ".cache" / "rsi-experiments"
HEX = re.compile("[0-9a-f]{64}")
NAME = re.compile("[a-z][a-z0-9_]{0,63}")
CASE = re.compile(
    r"(?:hotpot|lme):[1-9]\d*|beam:\d+-(?:multi_session_reasoning|temporal_reasoning|preference_following)-[01]"
    r"|holdout:\d+-(?:knowledge_update|instruction_following|information_extraction|contradiction_resolution)-[01]|fixture:(?:count|preference|positive|distractor|negative|unrelated)-\d+"
)


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(obj):
    return hashlib.sha256(encode(obj).encode()).hexdigest()


def require(condition):
    if not condition:
        raise ValueError("invalid or incomplete experiment record")


def private_dir(folder):
    folder.parent.mkdir(exist_ok=True, parents=True)
    if folder.is_symlink() or getattr(folder, "is_junction", lambda: False)():
        raise ValueError("expected a dedicated directory")
    try:
        folder.mkdir(mode=0o700)
    except FileExistsError:
        if not folder.is_dir() or not (folder / "history.sqlite").is_file():
            raise ValueError("directory is not an experiment store") from None
        if os.name != "nt" and folder.stat().st_mode & 0o077:
            raise ValueError("private directory required")
        return
    if os.name == "nt":
        # Apply permissions to the newly-created directory only, before creating files.
        identity = subprocess.check_output(["whoami.exe", "/user", "/fo", "csv", "/nh"])
        sid = re.search(rb"S-1-[0-9-]+", identity)[0].decode()
        subprocess.run(
            [
                "icacls.exe",
                str(folder),
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:(OI)(CI)F",
            ],
            check=True,
            capture_output=True,
        )


@contextmanager
def journal(folder=ROOT):
    folder = Path(folder)
    private_dir(folder)
    path = folder / "history.sqlite"
    if path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
        raise ValueError("expected independent file")
    with closing(sqlite3.connect(path, timeout=10)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        with db:
            db.execute("BEGIN IMMEDIATE")
            app = db.execute("PRAGMA application_id").fetchone()[0]
            tables = {
                r[0]
                for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            if not app and not tables:
                db.execute(f"PRAGMA application_id={APP}")
                db.execute("""CREATE TABLE rsi_reports(
                id TEXT PRIMARY KEY, parent TEXT REFERENCES rsi_reports(id) ON DELETE CASCADE,
                payload TEXT NOT NULL)""")
            elif app != APP or tables != {"rsi_reports"}:
                raise ValueError("refusing non-experiment database")
        yield Journal(db)


def hypothesis(component, action, params, *, code, inputs, protocol, evidence):
    require(NAME.fullmatch(component) and NAME.fullmatch(action))
    require(all(HEX.fullmatch(k) for k in (code, inputs, protocol, evidence)))
    return {
        "component": component,
        "action": action,
        "strategy": digest([component, action, params]),
        "code": code,
        "inputs": inputs,
        "protocol": protocol,
        "evidence": evidence,
    }


class Journal:
    def __init__(self, db):
        self.db = db

    def history(self, *, component=None, failure=None, strategy=None):
        found = []
        known = set()
        for key, parent, payload in self.db.execute(
            "SELECT id,parent,payload FROM rsi_reports ORDER BY rowid"
        ):
            row = json.loads(payload)
            require(
                digest(row) == key
                and row["parent"] == parent
                and (parent is None or parent in known)
            )
            known.add(key)
            if component and component != row["spec"]["component"]:
                continue
            if failure and failure not in row["failures"]:
                continue
            if strategy and strategy != row["spec"]["strategy"]:
                continue
            found.append(dict(row, id=key))
        return found

    def _insert(self, row):
        spec = row["spec"]
        require(
            set(spec)
            == {
                "component",
                "action",
                "strategy",
                "code",
                "inputs",
                "protocol",
                "evidence",
            }
        )
        require(all(NAME.fullmatch(spec[k]) for k in ("action", "component")))
        require(
            all(
                HEX.fullmatch(spec[k])
                for k in ("strategy", "code", "inputs", "protocol", "evidence")
            )
        )
        require(
            row["parent"] is None
            or any(r["id"] == row["parent"] for r in self.history())
        )
        key = digest(row)
        self.db.execute(
            "INSERT INTO rsi_reports VALUES(?,?,?) ON CONFLICT(id) DO NOTHING",
            (key, row["parent"], encode(row)),
        )
        return key

    def record(
        self,
        spec,
        *,
        source,
        source_hash,
        decision,
        failures,
        losses,
        gains,
        budget,
        parent=None,
    ):
        require(
            decision in ("reject", "hold", "validate") and HEX.fullmatch(source_hash)
        )
        require(source in ("v026", "v029", "v031", "v032", "v033", "v034") and all(NAME.fullmatch(f) for f in failures))
        require(all(CASE.fullmatch(case) for case in [*losses, *gains]))
        require(
            not set(losses) & set(gains)
            and all(
                k in ("calls", "tokens", "extra_calls", "extra_tokens")
                and type(v) is int
                and v >= 0
                for k, v in budget.items()
            )
        )
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.history()
            return self._insert(
                {
                    "spec": spec,
                    "source": source,
                    "source_hash": source_hash,
                    "decision": decision,
                    "failures": sorted(set(failures)),
                    "losses": sorted(set(losses)),
                    "gains": sorted(set(gains)),
                    "budget": budget,
                    "parent": parent,
                }
            )

    def propose(self, spec, parent, reason=""):
        """Check all prior rejections, including siblings. Never execute a proposal."""
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            rows = self.history()
            lineage = {r["id"]: r for r in rows}
            require(parent in lineage)
            old = [
                r
                for r in rows
                if r["decision"] == "reject"
                and r["spec"]["strategy"] == spec["strategy"]
            ]
            fields = ("code", "inputs", "evidence")
            same = [r for r in old if all(r["spec"][k] == spec[k] for k in fields)]
            if same:
                status = "blocked_duplicate"
            elif old and (
                not reason.strip()
                or reason not in {k for k in fields if spec[k] != old[-1]["spec"][k]}
            ):
                status = "needs_change_reason"
            else:
                status = "proposed"
            ancestors = []
            cursor = parent
            while cursor:
                r = lineage[cursor]
                ancestors.append(r)
                cursor = r["parent"]
            matches = same or old
            inherited = ancestors + matches
            result = {
                "parent": parent,
                "spec": spec,
                "decision": status,
                "reason": reason if reason in fields else "",
                "matches": sorted(r["id"] for r in matches),
                "failures": sorted({f for r in inherited for f in r["failures"]}),
                "losses": sorted({v for r in inherited for v in r["losses"]}),
                "gains": sorted({v for r in inherited for v in r["gains"]}),
                "provider_calls": 0,
                "promotion": False,
            }
            return dict(result, id=self._insert(result))

    def forget(self, key):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            # Also remove dependent sibling proposals retaining copied counterexamples.
            rows = self.history()
            removed = {key}
            for row in rows:
                if row["parent"] in removed or removed.intersection(
                    row.get("matches", [])
                ):
                    removed.add(row["id"])
            self.db.executemany(
                "DELETE FROM rsi_reports WHERE id=?", [(k,) for k in removed]
            )
