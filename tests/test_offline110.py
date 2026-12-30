"""Public-data and client checks for offline evidence analysis."""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from benchmarks.inputs110 import (
    OUT,
    check_freeze,
    evidence,
    indexed,
    rows,
    source_index,
    validate_cached_answer,
)
from memo_field import Field, evidence_features
from memo_field.cli import analyze_payload


class EvidenceClients(unittest.TestCase):
    def test_pure_stdin_without_database(self):
        doc = {
            "question": "Alice?",
            "sources": [{"text": "Alice X-marker", "date": "2025-04-19"}],
        }
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "absent.sqlite"
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "memo_field",
                    "--db",
                    str(db),
                    "evidence",
                    "-",
                ],
                input=json.dumps(doc),
                capture_output=True,
                encoding="utf8",
                check=True,
            )
            self.assertFalse(db.exists())
        self.assertEqual(json.loads(result.stdout), evidence_features(**doc))
        self.assertNotIn("X-marker", result.stdout)
        self.assertNotIn("a_empty", json.loads(result.stdout))
        self.assertEqual(analyze_payload({**doc, "answer": ""})["a_empty"], 1)

    def test_local_recall_hits_and_input_validation(self):
        f = Field(":memory:", "local", "default", offline=True)
        self.addCleanup(f.db.close)
        f.remember("北京 Python workshop", session="intro", reference_date="2025-07-14")
        q = "Python"
        hits = f.recall(q)["hits"]
        result = analyze_payload({"question": q, "sources": hits, "answer": "北京"})
        self.assertEqual(result["e_coverage"], 1)
        self.assertGreater(result["a_support"], 0)
        self.assertEqual(result["e_date_valid_rate"], 1)
        self.assertEqual(result, evidence_features(q, hits, "北京"))
        canonical = [
            {"text": "北京 Python workshop", "session": "intro", "date": "2025-07-14"}
        ]
        self.assertEqual(result, evidence_features(q, canonical, "北京"))
        for obj in (
            [],
            {},
            {"question": "ok", "sources": "no"},
            {"question": q, "sources": [None]},
            {"question": q, "sources": [{"text": 2}]},
            {"question": q, "sources": [], "answer": 1},
            {"question": q, "sources": [], "gold": "never"},
        ):
            with self.assertRaises(ValueError):
                analyze_payload(obj)


class InputChecks(unittest.TestCase):
    def test_case_without_site_packages(self):
        # -S keeps NumPy unavailable even on the development machine.
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-S",
                "-m",
                "benchmarks.evidence110",
                "--case",
                "beam_6_5",
            ],
            cwd=OUT.parents[2],
            capture_output=True,
            encoding="utf8",
            check=True,
        )
        row = json.loads(result.stdout)
        self.assertEqual(row["id"], "beam_6_5")
        self.assertEqual(row["display_zero_loss"], "1")
        self.assertLess(float(row["cascade_delta"]), 0)

    def test_pins_and_matrix(self):
        freeze = check_freeze()
        self.assertEqual(freeze["commit"], "6c3d5f3cece51128a5927ffb5d4e0eb03b72c262")
        self.assertIn("benchmarks/omni101.py", freeze["sha256"])
        self.assertIn("benchmarks/results/route101/routes.jsonl", freeze["sha256"])
        columns = json.loads((OUT / "columns.json").read_bytes())["columns"]
        self.assertEqual(columns, sorted(evidence_features("", [], "")))
        data = indexed(rows(OUT / "features.jsonl"))
        self.assertEqual(len(data), 1940)
        self.assertEqual(sum("default" in row for row in data.values()), 1540)
        for uid, row in data.items():
            self.assertEqual(
                set(row),
                {"id", "graph", "default"}
                if uid.startswith("locomo_")
                else {"id", "graph"},
            )
            for k in row.keys() - {"id"}:
                self.assertEqual(len(row[k]), len(columns))
                self.assertTrue(all(type(n) is float for n in row[k]))

    def test_fail_closed(self):
        with self.assertRaises(ValueError):
            indexed([{"id": "x"}, {"id": "x"}])
        with self.assertRaises(ValueError):
            source_index([("a", "s", "", "text")] * 2)
        with self.assertRaisesRegex(ValueError, "chunked"):
            evidence("q", ["s"], {"s": {"text": "x" * 15001}})
        with (
            patch("benchmarks.omni101.requests", return_value=[("item", "x", "y")]),
            self.assertRaisesRegex(ValueError, "answer mismatch"),
        ):
            validate_cached_answer({}, "", "", "not-a-request-digest", "test")

    def test_no_full_document_for_long_chunk(self):
        class Replay:
            def recall(self, *a, **kw):
                return {"hits": [{"source": "1", "body": "only this chunk"}]}

        source = {"1": {"text": "x" * 25000, "session": "s", "date": ""}}
        docs = evidence("test", ["1"], source, Replay())
        self.assertEqual([d["text"] for d in docs], ["only this chunk"])
        with self.assertRaisesRegex(ValueError, "replay order"):
            evidence("test", ["1", "1"], source, Replay())


@unittest.skipUnless(find_spec("numpy"), "optional numerical benchmark")
class PredictionChecks(unittest.TestCase):
    def test_group_isolation_and_fit(self):
        import numpy as np

        from benchmarks.predict110 import choose, crossfit, folds, within_auc

        x = np.array([[1, 0], [1, 2], [1, 4], [1, 5], [1, 8], [1, 10]], dtype=float)
        y = np.array([[0, 1], [1, 0], [0, 1], [0, 0], [0, 1], [1, 1]], dtype=float)
        parts = list(folds(["a", "a", "b", "c", "b", "c"]))
        p = crossfit(x, y, parts)
        for train, test in parts:
            other = y.copy()
            other[test] = 1 - y[test]
            np.testing.assert_array_equal(crossfit(x, other, parts)[test], p[test])
        # Changing one held-out query may not change any other prediction in the fold.
        altered = x.copy()
        altered[0] = [-1000, 123456]
        np.testing.assert_array_equal(crossfit(altered, y, parts)[1], p[1])
        with self.assertRaises(ValueError):
            crossfit(x, y, parts[:-1])
        with self.assertRaises(ValueError):
            list(folds(["one"] * 2))
        self.assertEqual(
            choose(np.array([[0.2, 0.2], [0.4, 0.3], [0.39, 0.3]]), 1, 0.1).tolist(),
            [1, 0, 1],
        )
        self.assertEqual(within_auc(y[:, 0], y[:, 0], parts), 1)
        self.assertEqual(within_auc(y[:, 0], np.zeros(6), parts), 0.5)
        self.assertIsNone(within_auc(np.ones(6), np.zeros(6), parts))

    def test_no_postdecision_signals(self):
        from benchmarks.predict110 import select_features

        names = [
            "q_1",
            "e_entity_coverage",
            "a_support",
            "a_empty",
            "id",
            "cat",
            "score",
        ]
        for stage, expected in {
            "constant": [],
            "question": [0],
            "retrieval": [0, 1],
            "draft": [0, 3],
            "combined": [0, 1, 2, 3],
        }.items():
            self.assertEqual(select_features(names, stage), expected)

    def test_nested_selection_is_fold_local(self):
        import numpy as np

        from benchmarks.predict110 import MODES, Study

        rng = np.random.default_rng(19)
        matrix = rng.normal(size=(24, 4))
        data = [
            {
                "group": str(i // 6),
                "scores": {m: float(rng.integers(2)) for m in MODES},
                "cost": dict.fromkeys(MODES, 1),
            }
            for i in range(24)
        ]
        altered = copy.deepcopy(data)
        for r in altered[:6]:
            r["scores"] = {k: 1 - v for k, v in r["scores"].items()}

        def compute(d):
            return Study(
                d, ["q_count", "e_a", "a_empty", "e_b"], matrix, "graph", "rc"
            ).nested()

        chosen, outputs = compute(data)
        after, changed = compute(altered)
        for key in chosen:
            self.assertEqual(chosen[key]["0"], after[key]["0"])
            np.testing.assert_array_equal(outputs[key][:6], changed[key][:6])
