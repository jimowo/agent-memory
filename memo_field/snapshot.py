"""Local operator commands for whole-database snapshots, never exposed over MCP."""

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate(db):
    columns = {row[1] for row in db.execute("PRAGMA table_info(memories)")}
    if not {"id", "owner", "space", "body", "name", "start", "status"} <= columns:
        raise ValueError("not a memo-field database")
    if (
        db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
        or db.execute("PRAGMA foreign_key_check").fetchone()
    ):
        raise ValueError("database consistency check failed")
    return db.execute("SELECT count(*) FROM memories").fetchone()[0]


def snapshot(source, destination, *, expected=None):
    """Back up a live database. Supply the backup digest to restore into a new path."""
    src = Path(source).resolve(strict=True)
    dst = Path(destination).absolute()
    if not src.is_file():
        raise ValueError("expected database file")

    def vacant():
        if any(
            os.path.lexists(str(dst) + suffix)
            for suffix in ("", "-wal", "-shm", "-journal")
        ):
            raise FileExistsError("destination or SQLite sidecar already exists")

    vacant()
    with tempfile.TemporaryDirectory(dir=dst.parent) as folder:
        tmp = Path(folder) / "snapshot.sqlite"
        tmp.touch(mode=0o600)
        if expected is None:
            with (
                closing(
                    sqlite3.connect(src.as_uri() + "?mode=ro", uri=True)
                ) as original,
                closing(sqlite3.connect(tmp)) as output,
            ):
                original.backup(output, pages=512)
                output.execute("PRAGMA journal_mode=DELETE")
        else:
            shutil.copyfile(src, tmp)
            if checksum(tmp) != expected:
                raise ValueError("snapshot checksum mismatch")
        with closing(sqlite3.connect(tmp.as_uri() + "?mode=ro", uri=True)) as check:
            rows = validate(check)
        digest = checksum(tmp)
        vacant()
        os.link(tmp, dst)
    return {"sha256": digest, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("backup", "restore"):
        sub = commands.add_parser(name)
        sub.add_argument("source")
        sub.add_argument("destination")
        if name == "restore":
            sub.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                snapshot(
                    args.source,
                    args.destination,
                    expected=getattr(args, "sha256", None),
                )
            )
        )
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
