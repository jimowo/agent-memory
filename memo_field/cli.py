"""Command-line entry point."""
import argparse
import json
import sqlite3
import sys

from .field import Field
from .mcp import TOOLS, invoke, schema, serve


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="memo-field · 记忆场")
    parser.add_argument("--offline",action="store_true",help="disable remote model calls")
    parser.add_argument("--db",default="memo.sqlite")
    parser.add_argument("--user",default="local")
    parser.add_argument("--space",default="default")
    parser.add_argument("command",choices=(*TOOLS,"mcp","tools"))
    parser.add_argument("arguments",nargs="?",default="{}",help="JSON object or - for stdin")
    opts = parser.parse_args()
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
