import unittest
from memo_field import Field
from memo_field.pagerank import relation, walk


class TestRelations(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(relation("主机 由 Team 负责。"), ("主机", "owner", "team"))
        for text in ("A 不依赖 B", "A depends on B?", "A 可能依赖 B"):
            self.assertIsNone(relation(text))

    def test_cycle(self):
        mass = walk({1: 1}, {1: {2: 1}, 2: {1: 1}}, 80)
        self.assertAlmostEqual(mass[1], 4 / 7)
        self.assertAlmostEqual(sum(mass.values()), 1)
        self.assertAlmostEqual(sum(walk({1: 1}, {1: {2: 1}}, 80).values()), 1)

    def test_branch_and_history(self):
        f = Field(":memory:", "dev", "prod")
        self.addCleanup(f.db.close)
        f.remember("Cart depends on Cache")
        f.remember("Cache uses Disk")
        old = f.remember("Cache owned by Old", key="owner")
        at = f.db.execute(
            "select start from memories where id=?", (old["id"],)
        ).fetchone()[0]
        new = f.remember("Cache owned by Ops", key="owner", replace=True)
        for mode in ("typed", "ppr"):

            def ids(date=""):
                return [
                    h["id"]
                    for h in f.recall("Who owns Cart", mode=mode, as_of=date)["hits"]
                ]

            self.assertEqual(ids()[1], new["id"])
            self.assertNotIn(old["id"], ids())
            self.assertIn(old["id"], ids(at))
            self.assertNotIn(new["id"], ids(at))

    def test_hub(self):
        f = Field(":memory:", "dev", "prod")
        self.addCleanup(f.db.close)
        f.remember("Cart depends on Shared")
        for i in range(9):
            f.remember(f"Shared uses Node{i}")
        for mode in ("graph", "ppr"):
            hits = f.recall("Cart dependencies", mode=mode)["hits"]
            self.assertTrue(hits)
            self.assertFalse(any("ppr" in h.get("via", []) for h in hits))
