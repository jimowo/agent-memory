import json
import unittest
from unittest.mock import Mock, patch

from memo_field import Field
from memo_field.mcp import invoke
from memo_field.review import review


class Transfer025(unittest.TestCase):
    def setUp(self):
        self.post = Mock()
        self.f = Field(":memory:", "dev", "demo", model_post=self.post)
        self.addCleanup(self.f.db.close)

    def test_render(self):
        for doc in (
            "root version is 2",
            "root depends on dep_a",
            "dep-a version is 1",
            "dep-a depends on root",
            "unused version is 3",
        ):
            self.f.remember(doc)
        result = invoke(self.f, "render_lock", {"root": "ROOT"})
        self.assertEqual(result["pins"], ["dep-a==1", "root==2"])
        self.assertEqual(len(result["evidence"]), 4)
        self.post.assert_not_called()
        with self.assertRaises(ValueError):
            self.f.render_lock("root", budget=2)
        self.f.remember("root version is 1")
        with self.assertRaises(ValueError):
            self.f.render_lock("root")

    def test_missing_version(self):
        self.f.remember("app version is 1")
        self.f.remember("app depends on database")
        with self.assertRaises(ValueError):
            self.f.render_lock("app")

    def test_qualified_name(self):
        person = self.f.remember("Orion White: An American artist.")
        self.f.remember(
            "Orion White (film): A film about an American artist named Orion White."
        )
        self.assertEqual(
            self.f.recall("Orion White artist", mode="entity_alias", limit=1)["hits"][
                0
            ]["id"],
            person["id"],
        )

    def test_review(self):
        mid = self.f.remember("River Park: River Park is in Miami.")["id"]
        self.post.return_value = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {"answer": "Miami", "quotes": ["River Park is in Miami."]}
                        )
                    }
                }
            ],
            "usage": {"total_tokens": 10},
        }
        answer = invoke(
            self.f, "review_answer", {"question": "Where is River Park?", "draft": ""}
        )
        self.assertEqual(answer["answer"], "Miami")
        self.assertEqual(answer["sources"], [mid])
        self.assertEqual(answer["usage"]["known_tokens"], 10)
        self.f.review_answer("Where is River Park?", "New York")
        self.post.assert_called_once()

    def test_ungrounded_and_malformed(self):
        for response in (
            "{}",
            "not JSON",
            '{"answer":"London","quotes":["It is in London."]}',
            '{"answer":"London","quotes":["It is in Rome."]}',
            '{"answer":"yes","quotes":["It is in Rome."]}',
        ):
            result = review(
                "Where?", "unknown", ["It is in Rome."], Mock(return_value=response)
            )
            self.assertFalse(result["changed"])

    def test_remote_opt_in(self):
        self.f.model_post = None
        self.f.remember("Blue Sky: a novel")
        with (
            patch.dict("os.environ", {"MEMO_ENABLE_ASK": "0"}),
            self.assertRaises(ValueError),
        ):
            self.f.review_answer("Who wrote Blue Sky?", "")

    def test_alias_restores_relation(self):
        self.f.remember("Air Control: Works with Desert Fox.")
        other = self.f.remember("Desert Fox (software): Controls the display.")
        for i in range(8):
            self.f.remember(f"Other {i}: Air Control application.")
        hits = self.f.recall("Air Control application", mode="entity_alias", limit=2)[
            "hits"
        ]
        self.assertIn(other["id"], [h["id"] for h in hits])
