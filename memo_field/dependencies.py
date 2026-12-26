"""Bounded package traversal and strict lock tool output validation."""

import json
import re
from collections import deque

NAME = r"[a-zA-Z0-9]+(?:[._-]+[a-zA-Z0-9]+)*"
VERSION = r"[a-zA-Z0-9][a-zA-Z0-9_.!+-]*"


def canonical(name):
    return re.sub(r"[-_.]+", "-", name.lower())


def resolve(field, root, at, budget):
    if not re.fullmatch(NAME, root) or not 1 <= budget <= 512:
        raise ValueError("invalid package or fact budget")
    field.db.create_function("package_name", 1, canonical, deterministic=True)
    queue = deque([canonical(root)])
    seen = set()
    issues = set()
    hits = []
    while queue and len(hits) < budget:
        package = queue.popleft()
        if package in seen:
            continue
        seen.add(package)
        versions = set()
        rows = field.rows(
            """SELECT id,body,source FROM memories WHERE
            owner=? AND space=? AND kind='fact' AND start<=? AND (end IS NULL OR end>?)
            AND package_name(substr(body,1,instr(body,' ')-1))=? ORDER BY id""",
            *field.scope,
            at,
            at,
            package,
        )
        for row in rows:
            tail = row["body"].split(" ", 1)[1]
            dep = re.fullmatch("depends on (" + NAME + ")", tail)
            version = re.fullmatch("version is (" + VERSION + ")", tail)
            if not dep and not version:
                continue
            if len(hits) == budget:
                issues.add(package)
                break
            hits.append(row)
            if dep:
                queue.append(canonical(dep[1]))
            else:
                versions.add(version[1])
        if len(versions) != 1:
            issues.add(package)
    issues.update(set(queue) - seen)
    return {"hits": hits, "packages": sorted(seen), "unresolved": sorted(issues)}


def render(snapshot):
    """Use one consistent snapshot. Never emit partial pins."""
    if snapshot["unresolved"]:
        raise ValueError(
            "unresolved dependencies: " + ", ".join(snapshot["unresolved"])
        )
    versions = {}
    for row in snapshot["hits"]:
        name, _, value = row["body"].partition(" ")
        if value.startswith("version is "):
            versions[canonical(name)] = value.removeprefix("version is ")
    if sorted(versions) != snapshot["packages"]:
        raise ValueError("incomplete version coverage")
    pins = [f"{k}=={versions[k]}" for k in sorted(versions)]
    return {
        "pins": validate_lock(json.dumps(pins), False),
        "evidence": [r["id"] for r in snapshot["hits"]],
    }


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate JSON key")
    return dict(pairs)


def validate_lock(raw, repair=True):
    """Normalize only unambiguous wrappers. Never guess missing pins."""
    if len(raw) > 65536:
        raise ValueError("oversized lock")
    text = raw.strip()
    fence = re.fullmatch(r"\x60{3}(?:json)?\s*(.*?)\s*\x60{3}", text, re.DOTALL)
    if repair and fence:
        text = fence[1]
    try:
        value = json.loads(text, object_pairs_hook=unique)
    except RecursionError as exc:
        raise ValueError("excessive nesting") from exc
    if (
        repair
        and isinstance(value, dict)
        and len(value) == 1
        and next(iter(value)) in {"content", "pins", "requirements"}
    ):
        value = next(iter(value.values()))
    if not isinstance(value, list) or not value:
        raise ValueError("expected a nonempty array")
    names = set()
    for pin in value:
        if not isinstance(pin, str) or not re.fullmatch(NAME + "==" + VERSION, pin):
            raise ValueError("invalid pin")
        name = canonical(pin.split("==")[0])
        if name in names:
            raise ValueError("duplicate package")
        names.add(name)
    return value
