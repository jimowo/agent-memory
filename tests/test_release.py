import sqlite3
import tempfile
import unittest
from datetime import UTC
from pathlib import Path
from unittest.mock import patch

from memo_field import Field
from memo_field.snapshot import snapshot


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "live db.sqlite"
        self.copy = self.source.with_name("backup.sqlite")
        self.restore = self.source.with_name("restored.sqlite")

    def connect(self, path, owner="user", space="app"):
        field = Field(path, owner, space, offline=True)
        self.addCleanup(field.db.close)
        return field

    def test_live_wal_and_recovery(self):
        a = self.connect(self.source)
        b = self.connect(self.source, space="other")
        c = self.connect(self.source, owner="other")
        for f, t in ((a, "alpha"), (b, "bravo"), (c, "charlie")):
            f.remember("cache " + t, key="cache")
        self.assertTrue(Path(str(self.source) + "-wal").exists())
        manifest = snapshot(self.source, self.copy)
        self.assertEqual(manifest["rows"], 3)
        a.remember("cache replacement", key="cache", replace=True)
        self.assertEqual(
            snapshot(self.copy, self.restore, expected=manifest["sha256"]), manifest
        )
        for user, space, value in (
            ("user", "app", "alpha"),
            ("user", "other", "bravo"),
            ("other", "app", "charlie"),
        ):
            f = self.connect(self.restore, user, space)
            self.assertEqual(
                [x["body"] for x in f.recall("cache")["hits"]], ["cache " + value]
            )

    def test_reject(self):
        self.connect(self.source).remember("token")
        tag = snapshot(self.source, self.copy)["sha256"]
        with self.assertRaises(FileExistsError):
            snapshot(self.source, self.copy)
        with self.assertRaises(FileExistsError):
            snapshot(self.copy, self.source, expected=tag)
        self.copy.write_bytes(b"damaged")
        with self.assertRaises(ValueError):
            snapshot(self.copy, self.restore, expected=tag)
        self.assertFalse(self.restore.exists())
        with self.assertRaises((ValueError, sqlite3.Error)):
            snapshot(self.copy, self.restore)
        self.assertFalse(self.restore.exists())
        side = Path(str(self.restore) + "-wal")
        side.touch()
        with self.assertRaises(FileExistsError):
            snapshot(self.source, self.restore)

    def test_offline(self):
        f = self.connect(self.source)
        with (
            patch("memo_field.enrichment.model_name", return_value="configured"),
            patch("memo_field.enrichment.post", side_effect=AssertionError) as post,
        ):
            saved = f.remember("cache location", enrich="rules")
            f.profile(saved["id"], rebuild="rules")
            self.assertEqual(f.recall("cache", mode="enriched")["fallback"], "graph")
            for operation in (
                lambda: f.ask("cache"),
                lambda: f.review_answer("cache", "draft"),
                lambda: f.remember("cache", enrich="llm"),
                lambda: f.profile(saved["id"], rebuild="llm"),
            ):
                with self.assertRaisesRegex(ValueError, "offline"):
                    operation()
            post.assert_not_called()

    def test_delete_reopen(self):
        f = self.connect(self.source)
        other = self.connect(self.source, space="private")
        a = f.remember("alpha version one", key="port", enrich="rules")
        f.remember("alpha version two", key="port", replace=True, enrich="rules")
        other.remember("alpha version three", key="port")
        with self.assertRaises(ValueError):
            other.forget(a["id"])
        self.assertEqual(f.forget(a["id"])["deleted"], 2)
        f.db.close()
        f = self.connect(self.source)
        for mode in ("graph", "classic", "typed", "ppr", "atomic", "entity_alias"):
            self.assertEqual(f.recall("alpha", mode=mode)["hits"], [])
        self.assertEqual(len(other.recall("alpha")["hits"]), 1)
        self.assertFalse(f.rows("PRAGMA foreign_key_check"))

    def test_low_resolution_clock(self):
        f = self.connect(self.source)
        g = self.connect(self.source)
        from datetime import datetime

        with patch("memo_field.field.datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 1, 1, tzinfo=UTC)
            first = f.remember("cache alpha", key="cache")
            second = g.remember("cache beta", key="cache", replace=True)
            pending = f.remember("cache gamma", key="cache")
            third = g.resolve(pending["id"], True)
            self.assertLess(first["start"], second["start"])
            self.assertLess(second["start"], third["start"])
            for r in (first, second, third):
                self.assertEqual(
                    f.recall("cache", as_of=r["start"])["hits"][0]["id"], r["id"]
                )
            self.assertEqual(f.recall("cache")["hits"][0]["id"], third["id"])
