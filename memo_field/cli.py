"""Command-line entry point."""
import argparse
import json
import sqlite3
import sys

from .field import Field
from .evidence import evidence_features, source_fields
from .mcp import TOOLS, invoke, schema, serve


def analyze_payload(data):
    """Validate explicitly supplied evidence before extracting offline features."""
    if not isinstance(data, dict) or set(data) - {"question", "sources", "answer"}:
        raise ValueError("expected question, sources and optional answer")
    if not isinstance(data.get("question"), str) or not isinstance(data.get("sources"), list):
        raise ValueError("question must be a string and sources an ordered array")
    answer = data.get("answer")
    if answer is not None and not isinstance(answer, str):
        raise ValueError("answer must be a string or null")
    for item in data["sources"]:
        if not isinstance(item, dict):
            raise ValueError("expected an object per source")
        if not all(isinstance(v, str) for v in source_fields(item)):
            raise ValueError("expected source text and optional session/date strings")
    return evidence_features(data["question"], data["sources"], answer)


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="memo-field · 记忆场")
    parser.add_argument("--offline",action="store_true",help="disable remote model calls")
    parser.add_argument("--db",default="memo.sqlite")
    parser.add_argument("--user",default="local")
    parser.add_argument("--space",default="default")
    parser.add_argument("command",choices=(*TOOLS,"mcp","tools","evidence"))
    parser.add_argument("arguments",nargs="?",default="{}",help="JSON object or - for stdin")
    opts = parser.parse_args()
    if opts.command == "evidence":
        # The standalone diagnostic must not even create a database.
        try:
            raw = sys.stdin.read() if opts.arguments == "-" else opts.arguments
            print(json.dumps(analyze_payload(json.loads(raw)), allow_nan=False, indent=2))
        except (ValueError, TypeError) as exc:
            parser.error(str(exc))
        return
    if opts.command == "tools":
        print(json.dumps([schema(n) for n in TOOLS],indent=2))
        sys.exit()
    field = Field(opts.db,opts.user,opts.space,offline=opts.offline)
    try:
        if opts.command == "mcp":
            serve(field)
        else:
            payload = sys.stdin.read() if opts.arguments=="-" else opts.arguments
            print(json.dumps(invoke(field,opts.command,json.loads(payload)),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,sqlite3.Error,OverflowError) as exc:
        parser.error(str(exc))
    finally:
        field.db.close()
