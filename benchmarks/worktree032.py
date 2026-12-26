"""Bounded source rewrites in an ephemeral, detached Git worktree."""

import ast
import difflib
import json
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from . import trials031 as old
from .experiment_store import require
from .memory030 import sha

ROOT = Path(__file__).resolve().parents[1]
TAG = "v0.31.0-rc.1"
BASE = "a3383a4010e735a962e1f6cc76b6d87f36620797"
TARGET = "benchmarks/trials031.py"
LOCKED = [
    TARGET,
    "benchmarks/run031.py",
    "benchmarks/scheduler031.py",
    "benchmarks/protocol031.md",
    "memo_field/liteftp.py",
    "memo_field/ars.py",
    "memo_field/closerouter.py",
]
OUT = ROOT / "benchmarks/results/v032"
WORK = ROOT / ".cache/rc032"


def git(path, *args):
    return (
        subprocess.run(["git", "-C", str(path), *args], capture_output=True, check=True)
        .stdout.decode("utf8")
        .replace("\r\n", "\n")
    )


def check_parent():
    require(git(ROOT, "rev-parse", TAG + "^{}").strip() == BASE)
    for f in LOCKED:
        require(
            (ROOT / f).read_text(encoding="utf8") == git(ROOT, "show", BASE + ":" + f)
        )
    return {f: sha(ROOT / f) for f in LOCKED}


def diagnosis(rows):
    data = json.loads((ROOT / "benchmarks/results/v031/paired.json").read_bytes())
    by_id = {r["id"]: r for r in rows}
    issues = []
    for r in data:
        for arm in old.ARMS[1:]:
            if r["base"]["score"] <= r[arm]["score"]:
                continue
            case = by_id[r["id"]]
            base, new = case["contexts"][old.BASE], case["contexts"][arm]
            edits = [
                (len(base.get(k, ["", ""])[1]), len(v[1]))
                for k, v in new.items()
                if base.get(k) != v
            ]
            require(edits and r[arm]["wrong"])
            issues.append(
                {"id": r["id"], "arm": arm, "edits": edits, "category": r["cat"]}
            )
    require(len(issues) == len({r["id"] for r in issues}) == 8)
    return issues


def rewrite(source, issues):
    start = source.index("def contexts(")
    end = source.index("def dataset()")
    body = source[start:end]
    if any(x["arm"] == old.ADD for x in issues):
        a = body.index("            novel =")
        b = body.index("                candidates.append", a)
        body = (
            body[:a]
            + """            # A new session alone is insufficient. Require a missing fact and an anchor.
            anchored = match & terms(seen)
            temporal = bool(ANCHOR.search(q))
            if match & missing and anchored and (not temporal or ANCHOR.search(text)):
"""
            + body[b:]
        )
        body = body.replace('        sessions = {k.split(":")[0] for k in refs}\n', "")
    if any(
        a and b * 2 < a for x in issues if x["arm"] == old.TRIM for a, b in x["edits"]
    ):
        a = body.index("            short =")
        b = body.index("                trim[k] =", a)
        body = (
            body[:a]
            + r"""            kept = []
            for sentence in sentences:
                boilerplate = re.fullmatch(
                    r"(?:assistant:\s*)?(?:sure|absolutely|certainly|of course|great question|hope this helps)[.!, ]*",
                    sentence, re.IGNORECASE,
                )
                if CONSTRAINT.search(sentence) or not (boilerplate or sentence in kept):
                    kept.append(sentence)
            if len(kept) == len(sentences):
                continue
            short = " ".join(kept)
            if not short.startswith("assistant:"):
                short = "assistant: " + short
            if len(value) * 0.75 <= len(short) < len(value):
"""
            + body[b:]
        )
    return source[:start] + body + source[end:]


def function(source):
    (node,) = [
        x
        for x in ast.parse(source).body
        if isinstance(x, ast.FunctionDef) and x.name == "contexts"
    ]
    env = {
        k: getattr(old, k)
        for k in (
            "ars",
            "liteftp",
            "terms",
            "re",
            "ANCHOR",
            "CONFIRM",
            "CONSTRAINT",
            "BASE",
            "ADD",
            "TRIM",
        )
    }
    exec(compile(ast.Module(body=[node], type_ignores=[]), TARGET, "exec"), env)  # noqa: S102 - pinned source plus fixed literals only
    return env["contexts"]


def verify(path, expected):
    require(git(path, "rev-parse", "HEAD").strip() == BASE)
    require(git(path, "diff", "HEAD", "--name-only").splitlines() == [TARGET])
    require(not git(path, "ls-files", "--others", "--exclude-standard").strip())
    require((path / TARGET).read_text(encoding="utf8") == expected)


@contextmanager
def sandbox(issues):
    original = check_parent()
    source = git(ROOT, "show", BASE + ":" + TARGET)
    candidate = rewrite(source, issues)
    require(candidate != source)
    WORK.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        path = Path(tmp) / "checkout"
        git(ROOT, "worktree", "add", "--detach", str(path), BASE)
        try:
            (path / TARGET).write_text(candidate, encoding="utf8", newline="\n")
            verify(path, candidate)
            patch = "".join(
                difflib.unified_diff(
                    source.splitlines(True),
                    candidate.splitlines(True),
                    "a/" + TARGET,
                    "b/" + TARGET,
                )
            )
            yield function(candidate), patch, original, path
            verify(path, candidate)
        finally:
            git(ROOT, "worktree", "remove", "--force", str(path))
            require(not path.exists() and check_parent() == original)
