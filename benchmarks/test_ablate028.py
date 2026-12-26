import unittest

from memo_field import Field
from memo_field.tracking import Tagged, references
from tests.test_ask import FakeModels

from .ablate028 import Intervention, targets


class TestAblation(unittest.TestCase):
    def test_target_intersection(self):
        paths = {"dense": [1, 2, 3], "graph": [2], "citations": [1, 2, 4, 1]}
        self.assertEqual(targets({"tracking": {"stages": paths}}), [1])

    def test_mask_renumbered_and_repeated(self):
        exp = Intervention("read", [2])
        exp.bind({"A": 1, "B": 2}, [])
        data = Tagged({"facts": {5: "drop", 7: "keep", 8: "drop"}}, ["B", "A", "B"])
        out = exp.filter(data)
        self.assertEqual(out["facts"], {7: "keep"})
        self.assertEqual(references(out), ("A",))
        self.assertEqual(len(data["facts"]), 3)
        self.assertEqual(
            exp.filter(Tagged({"evidence": [1, 2]}, ["A", "B"]))["evidence"], [1]
        )
        self.assertEqual(
            exp.filter({"new": {"B": 1}, "original": {"A": 1}}),
            {"new": {}, "original": {"A": 1}},
        )
        with self.assertRaises(ValueError):
            exp.bind({"A": 1}, [])

    def test_bridge_preserves_parent(self):
        f = Field(":memory:", "dev", "test")
        self.addCleanup(f.db.close)
        a, b, c = [
            f.remember(text, session=str(i))["id"]
            for i, text in enumerate(
                ["小明在华为工作", "华为总部位于深圳", "深圳位于广东"]
            )
        ]
        self.assertEqual(f.recall("小明")["hits"][-1]["via_ids"], [a, b])
        f._ablation = Intervention("bridge", [b])
        self.assertEqual([r["id"] for r in f.recall("小明")["hits"]], [a, b])
        self.assertIn(b, f._ablation.parents)
        f._ablation = Intervention("bridge", [c])
        self.assertEqual(f.recall("小明")["hits"][-1]["id"], c)

    def test_backfill_and_read(self):
        f = Field(":memory:", "dev", "test", model_post=FakeModels())
        self.addCleanup(f.db.close)
        ids = [f.remember(f"user: cobalt {i}", session=str(i))["id"] for i in range(51)]

        def stages(arm):
            f._ablation = Intervention(arm, [ids[49]])
            return f.ask("How many zebra items?", track=True)["tracking"]["stages"]

        base = stages("base")
        self.assertEqual(base["dense"], ids[:50])
        self.assertIn(ids[49], base["injected"])
        self.assertEqual(stages("recall")["dense"], ids[:49] + ids[50:])
        read = stages("read")
        self.assertEqual(read["ranking"], base["ranking"])
        self.assertNotIn(ids[49], read["injected"])
