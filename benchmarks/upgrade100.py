"""Exercise old tagged writers and an isolated wheel. No user DB or network."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from .experiment_store import require

ROOT = Path(__file__).resolve().parents[1]
TAGS = {
    "v0.14.0-rc.1": "7226303083f6c60a4e0f7339ae422e0f59b24cdb",
    "v0.35.0-rc.1": "aedc94c95b878a20d17f81e050e12849fcdf7a96",
}


def execute(root, package, module, args, stdin=""):
    code = "import sys,runpy;sys.path.insert(0,sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name='__main__',alter_sys=True)"
    return subprocess.run(
        [sys.executable, "-I", "-X", "utf8", "-c", code, str(package), module, *args],
        cwd=root,
        input=stdin,
        encoding="utf8",
        stdout=subprocess.PIPE,
        check=True,
        timeout=30,
    ).stdout


def verify(installed):
    require((installed / "memo_field/__init__.py").is_file())
    for tag, commit in TAGS.items():
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root / "source.zip"
            require(
                subprocess.check_output(
                    ["git", "rev-parse", tag + "^{}"], cwd=ROOT, text=True
                ).strip()
                == commit
            )
            subprocess.run(
                [
                    "git",
                    "archive",
                    "--format=zip",
                    "-o",
                    str(archive),
                    commit,
                    "memo_field",
                ],
                cwd=ROOT,
                check=True,
            )

            def cli(pkg, db, tool, *, root=root, **kwargs):
                return json.loads(
                    execute(
                        root,
                        pkg,
                        "memo_field",
                        ["--db", db, tool, "-"],
                        json.dumps(kwargs),
                    )
                )

            def copy(*args, root=root):
                return json.loads(execute(root, installed, "memo_field.snapshot", args))

            previous = cli(
                archive,
                "original.sqlite",
                "remember",
                text="构建缓存 cache alpha",
                key="build",
            )
            cli(
                archive,
                "original.sqlite",
                "remember",
                text="构建缓存 cache bravo",
                key="build",
                replace=True,
            )
            original = cli(archive, "original.sqlite", "tools")
            snap = copy("backup", "original.sqlite", "pre.sqlite")
            require(snap["rows"] == 2)
            for name in ("upgraded.sqlite", "rollback.sqlite"):
                require(
                    copy("restore", "pre.sqlite", name, "--sha256", snap["sha256"])
                    == snap
                )
            for _ in range(2):
                current = cli(installed, "upgraded.sqlite", "recall", query="构建缓存")
                history = cli(
                    installed,
                    "upgraded.sqlite",
                    "recall",
                    query="cache",
                    as_of=previous["start"],
                )
                require(
                    current["hits"][0]["body"].endswith("bravo")
                    and history["hits"][0]["body"].endswith("alpha")
                )
            require(
                cli(archive, "rollback.sqlite", "recall", query="cache")["hits"][0][
                    "body"
                ].endswith("bravo")
            )
            requests = [
                ("initialize", {}),
                ("tools/list", {}),
                (
                    "tools/call",
                    {
                        "name": "recall",
                        "arguments": {"query": "cache", "mode": "enriched"},
                    },
                ),
                ("tools/call", {"name": "ask", "arguments": {"question": "cache"}}),
                (
                    "tools/call",
                    {"name": "remember", "arguments": {"text": "offline test"}},
                ),
                ("ping", {}),
            ]
            stdin = "".join(
                json.dumps({"id": i, "jsonrpc": "2.0", "method": m, "params": p}) + "\n"
                for i, (m, p) in enumerate(requests)
            )
            out = execute(
                root,
                installed,
                "memo_field",
                ["--db", "upgraded.sqlite", "--offline", "mcp"],
                stdin,
            )
            replies = [json.loads(line) for line in out.splitlines()]
            require([r["id"] for r in replies] == list(range(len(requests))))
            hello, tools, recall, ask, write, ping = [r["result"] for r in replies]
            require(
                hello["serverInfo"]["version"] == "1.0.0rc1"
                and hello["protocolVersion"] == "2025-06-18"
            )
            require(
                not write["isError"]
                and not ping
                and ask["isError"]
                and "offline" in ask["content"][0]["text"]
            )
            result = json.loads(recall["content"][0]["text"])
            require(
                result["fallback"] == "graph"
                and result["hits"][0]["body"].endswith("bravo")
            )
            if tag == "v0.35.0-rc.1":
                require(original == tools["tools"])
            print(
                tag, "migration, reopen, rollback, CLI and MCP OK", len(tools["tools"])
            )


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
