import copy
import json
import math
import unittest

from memo_field.evidence import evidence_features


def _pick(features, prefix):
    return {k: v for k, v in features.items() if k.startswith(prefix)}


class TestEvidence110(unittest.TestCase):
    def setUp(self):
        self.question = "When did Alice visit Paris in 2024?"
        self.sources = [
            {
                "text": "Alice visited Paris in 2024. She paid 42 euros.",
                "session": "s1",
                "date": "2024-03-01",
            },
            {
                "text": "Bob likes apples.",
                "session": "s2",
                "date": "2024-03-11",
            },
        ]
        self.answer = "Alice visited Paris in 2024 and paid 42 euros."

    def test_phase_isolation(self):
        without = evidence_features(self.question, self.sources)
        empty_answer = evidence_features(self.question, self.sources, answer="")
        with_answer = evidence_features(self.question, self.sources, self.answer)

        self.assertFalse([k for k in without if k.startswith("a_")])
        self.assertTrue([k for k in empty_answer if k.startswith("a_")])
        self.assertTrue([k for k in with_answer if k.startswith("a_")])

        self.assertEqual(_pick(without, "q_"), _pick(empty_answer, "q_"))
        self.assertEqual(_pick(without, "e_"), _pick(empty_answer, "e_"))
        self.assertEqual(_pick(without, "q_"), _pick(with_answer, "q_"))
        self.assertEqual(_pick(without, "e_"), _pick(with_answer, "e_"))

    def test_question_features_ignore_sources_and_answer(self):
        variants = [
            [],
            [{"text": "", "session": "", "date": ""}],
            [
                {
                    "text": "Totally unrelated text about quantum chromodynamics.",
                    "session": "x",
                    "date": "1999-01-01",
                }
            ],
            self.sources,
        ]
        baseline = None
        for sources in variants:
            for answer in (None, "", "yes", "I don't know."):
                result = evidence_features(self.question, sources, answer)
                q_only = _pick(result, "q_")
                if baseline is None:
                    baseline = q_only
                self.assertEqual(q_only, baseline)

    def test_stable_columns_and_finite_values(self):
        samples = [
            ("", []),
            ("?", [{"text": "?", "session": "", "date": ""}]),
            (
                "中文问题吗？",
                [{"text": "中文回答", "session": "a", "date": "2024-01-01"}],
            ),
            (self.question, self.sources),
        ]
        base_keys = list(evidence_features("", []).keys())
        for question, sources in samples:
            for answer in (None, "ok"):
                result = evidence_features(question, sources, answer)
                self.assertIsInstance(result, dict)
                if answer is None:
                    self.assertEqual(list(result.keys()), base_keys)
                else:
                    self.assertEqual(
                        list(result.keys()),
                        base_keys + list(_pick(result, "a_").keys()),
                    )
                for key, value in result.items():
                    self.assertTrue(key.startswith(("q_", "e_", "a_")), key)
                    self.assertIsInstance(value, float, key)
                    self.assertTrue(math.isfinite(value), key)
                    if key != "a_support_gain":
                        self.assertGreaterEqual(value, 0.0, key)
                rates = (
                    "e_coverage",
                    "e_coverage_top1",
                    "e_coverage_top3",
                    "e_missing_terms",
                    "e_rank_concentration",
                    "e_rank_entropy",
                    "e_rank_weighted_coverage",
                    "e_session_dispersion",
                    "e_session_entropy",
                    "e_top_session_share",
                    "e_duplicate_rate",
                    "e_similarity_mean",
                    "e_entity_coverage",
                    "e_entity_top1",
                    "e_entity_missing",
                    "e_time_coverage",
                    "e_number_coverage",
                    "e_date_valid_rate",
                    "e_date_monotonic",
                    "a_support",
                    "a_support_top1",
                    "a_support_max",
                    "a_missing",
                    "a_question_overlap",
                    "a_max_similarity",
                )
                for key in rates:
                    if key in result:
                        self.assertLessEqual(result[key], 1.0, key)

    def test_determinism_and_input_immutability(self):
        question = self.question
        sources = copy.deepcopy(self.sources)
        answer = self.answer
        before = copy.deepcopy(sources)
        first = evidence_features(question, sources, answer)
        second = evidence_features(question, sources, answer)
        self.assertEqual(first, second)
        self.assertEqual(sources, before)
        self.assertEqual(question, self.question)
        self.assertEqual(answer, self.answer)

    def test_empty_and_malformed_inputs(self):
        result = evidence_features("", [])
        self.assertEqual(result["q_empty"], 1.0)
        self.assertEqual(result["q_token_count"], 0.0)
        self.assertEqual(result["e_source_count"], 0.0)
        self.assertEqual(result["e_empty"], 1.0)
        self.assertEqual(result["e_coverage"], 0.0)
        self.assertEqual(result["e_date_valid_rate"], 0.0)

        malformed = [
            None,
            "not-a-dict",
            {},
            {"text": None, "session": 3, "date": None},
            {"text": "alpha", "session": "s", "date": "not-a-date"},
        ]
        result = evidence_features("alpha", malformed, "")
        self.assertEqual(result["e_source_count"], 3.0)
        self.assertEqual(result["e_date_valid_rate"], 0.0)
        self.assertEqual(result["a_empty"], 1.0)
        self.assertEqual(result["a_nonempty"], 0.0)
        self.assertEqual(result["a_refusal_or_empty"], 1.0)
        self.assertEqual(result["a_missing"], 1.0)
        self.assertTrue(all(math.isfinite(v) for v in result.values()))

        with_no_sources = evidence_features("anything", [], "some answer")
        self.assertEqual(with_no_sources["a_support"], 0.0)
        self.assertEqual(with_no_sources["a_missing"], 1.0)
        self.assertEqual(with_no_sources["a_support_max"], 0.0)

    def test_multilingual(self):
        chinese = evidence_features(
            "小明昨天去了北京吗？",
            [{"text": "小明昨天去了北京。", "session": "甲", "date": "2024-02-01"}],
            "小明昨天去了北京。",
        )
        self.assertGreater(chinese["q_token_count"], 0)
        self.assertEqual(chinese["q_has_time"], 1.0)
        self.assertGreater(chinese["e_coverage"], 0.0)
        self.assertEqual(chinese["e_time_coverage"], 1.0)
        self.assertGreater(chinese["a_support"], 0.0)
        self.assertEqual(chinese["a_is_refusal"], 0.0)

        french = evidence_features(
            "Quand est-ce que Café Lumière a ouvert en 2019 ?",
            [
                {
                    "text": "Café Lumière a ouvert en 2019.",
                    "session": "s",
                    "date": "2019-05-01",
                }
            ],
            "Café Lumière a ouvert en 2019.",
        )
        self.assertGreater(french["q_has_time"], 0.0)
        self.assertGreater(french["e_coverage"], 0.0)
        self.assertEqual(french["e_time_coverage"], 1.0)
        self.assertEqual(french["e_number_coverage"], 1.0)
        self.assertTrue(all(math.isfinite(v) for v in french.values()))

    def test_coverage_and_rank_concentration(self):
        question = "alpha beta gamma"
        relevant = {"text": "alpha beta gamma", "session": "r", "date": "2024-01-01"}
        irrelevant = {"text": "delta epsilon", "session": "i", "date": "2024-01-01"}
        top = evidence_features(question, [relevant, irrelevant])
        bottom = evidence_features(question, [irrelevant, relevant])
        self.assertEqual(top["e_coverage"], 1.0)
        self.assertEqual(bottom["e_coverage"], 1.0)
        self.assertEqual(top["e_coverage_top1"], 1.0)
        self.assertEqual(bottom["e_coverage_top1"], 0.0)
        self.assertEqual(top["e_coverage_top3"], 1.0)
        self.assertEqual(top["e_rank_concentration"], 1.0)
        self.assertEqual(bottom["e_rank_concentration"], 0.0)
        self.assertGreater(
            top["e_rank_weighted_coverage"], bottom["e_rank_weighted_coverage"]
        )
        self.assertEqual(top["e_rank_entropy"], 0.0)
        self.assertEqual(bottom["e_rank_entropy"], 0.0)

        split = evidence_features(
            question,
            [
                {"text": "alpha beta", "session": "a", "date": "2024-01-01"},
                {"text": "gamma delta", "session": "b", "date": "2024-01-01"},
            ],
        )
        self.assertAlmostEqual(split["e_rank_concentration"], 2 / 3, places=6)
        self.assertAlmostEqual(split["e_rank_entropy"], 0.918296, places=5)

    def test_session_dispersion(self):
        texts = [
            {"text": "alpha", "session": "same", "date": "2024-01-01"},
            {"text": "beta", "session": "same", "date": "2024-01-01"},
            {"text": "gamma", "session": "same", "date": "2024-01-01"},
        ]
        same = evidence_features("alpha", texts)
        self.assertEqual(same["e_session_count"], 1.0)
        self.assertAlmostEqual(same["e_session_dispersion"], 1 / 3, places=6)
        self.assertEqual(same["e_top_session_share"], 1.0)
        self.assertEqual(same["e_session_entropy"], 0.0)

        spread = [
            {"text": "alpha", "session": "a", "date": "2024-01-01"},
            {"text": "beta", "session": "b", "date": "2024-01-01"},
            {"text": "gamma", "session": "c", "date": "2024-01-01"},
        ]
        distinct = evidence_features("alpha", spread)
        self.assertEqual(distinct["e_session_count"], 3.0)
        self.assertEqual(distinct["e_session_dispersion"], 1.0)
        self.assertAlmostEqual(distinct["e_top_session_share"], 1 / 3, places=6)
        self.assertAlmostEqual(distinct["e_session_entropy"], 1.0, places=6)

    def test_duplicates_and_similarity(self):
        duplicated = [
            {"text": "alpha beta.", "session": "a", "date": "2024-01-01"},
            {"text": "alpha   beta.", "session": "b", "date": "2024-01-01"},
            {"text": "alpha beta.", "session": "c", "date": "2024-01-01"},
        ]
        result = evidence_features("alpha", duplicated)
        self.assertAlmostEqual(result["e_duplicate_rate"], 2 / 3, places=6)
        self.assertAlmostEqual(result["e_similarity_mean"], 1.0, places=6)

        distinct = evidence_features(
            "alpha",
            [
                {"text": "alpha one", "session": "a", "date": "2024-01-01"},
                {"text": "beta two", "session": "b", "date": "2024-01-01"},
                {"text": "gamma three", "session": "c", "date": "2024-01-01"},
            ],
        )
        self.assertEqual(distinct["e_duplicate_rate"], 0.0)
        self.assertLess(distinct["e_similarity_mean"], 0.5)

    def test_entity_time_and_number_constraints(self):
        question = "Did Alice pay 42 dollars in 2024?"
        present = evidence_features(
            question,
            [
                {
                    "text": "Alice paid 42 dollars in 2024.",
                    "session": "s",
                    "date": "2024-01-01",
                }
            ],
        )
        self.assertEqual(present["q_entity_count"], 1.0)
        self.assertEqual(present["q_has_entity"], 1.0)
        self.assertEqual(present["q_has_number"], 1.0)
        self.assertEqual(present["q_number_count"], 2.0)
        self.assertEqual(present["q_has_time"], 1.0)
        self.assertEqual(present["e_entity_coverage"], 1.0)
        self.assertEqual(present["e_entity_top1"], 1.0)
        self.assertEqual(present["e_entity_missing"], 0.0)
        self.assertEqual(present["e_time_coverage"], 1.0)
        self.assertEqual(present["e_number_coverage"], 1.0)

        missing = evidence_features(
            question,
            [
                {
                    "text": "Bob paid 42 dollars in 2024.",
                    "session": "s",
                    "date": "2024-01-01",
                }
            ],
        )
        self.assertEqual(missing["e_entity_coverage"], 0.0)
        self.assertEqual(missing["e_entity_missing"], 1.0)
        self.assertEqual(missing["e_number_coverage"], 1.0)
        self.assertEqual(missing["e_time_coverage"], 1.0)

        quoted = evidence_features(
            'What does "Zanzibar Protocol" say?',
            [
                {
                    "text": "The Zanzibar Protocol applies.",
                    "session": "s",
                    "date": "2024-01-01",
                }
            ],
        )
        self.assertGreaterEqual(quoted["q_entity_count"], 1.0)
        self.assertEqual(quoted["e_entity_coverage"], 1.0)

        no_entity = evidence_features("what happened?", [])
        self.assertEqual(no_entity["q_entity_count"], 0.0)
        self.assertEqual(no_entity["q_has_entity"], 0.0)
        self.assertEqual(no_entity["e_entity_coverage"], 0.0)
        self.assertEqual(no_entity["e_time_coverage"], 0.0)
        self.assertEqual(no_entity["e_number_coverage"], 0.0)

    def test_conflict_cues(self):
        opposing = evidence_features(
            "Is Alice here?",
            [
                {"text": "Alice is not here.", "session": "a", "date": "2024-01-01"},
                {"text": "Alice is here.", "session": "b", "date": "2024-01-01"},
            ],
        )
        self.assertEqual(opposing["e_conflict_negation"], 1.0)
        self.assertEqual(opposing["e_conflict_any"], 1.0)

        agreeing = evidence_features(
            "Is Alice here?",
            [
                {"text": "Alice is here.", "session": "a", "date": "2024-01-01"},
                {"text": "Alice is here today.", "session": "b", "date": "2024-01-01"},
            ],
        )
        self.assertEqual(agreeing["e_conflict_negation"], 0.0)

        numbers = evidence_features(
            "How many?",
            [
                {"text": "Count is 10.", "session": "a", "date": "2024-01-01"},
                {"text": "Count is 20.", "session": "b", "date": "2024-01-01"},
            ],
        )
        self.assertEqual(numbers["e_conflict_number"], 1.0)
        self.assertEqual(numbers["e_conflict_negation"], 0.0)
        self.assertEqual(numbers["e_conflict_date"], 0.0)
        self.assertEqual(numbers["e_conflict_cue"], 0.0)
        self.assertEqual(numbers["e_conflict_any"], 1.0)

        dates = evidence_features(
            "When?",
            [
                {"text": "alpha", "session": "a", "date": "2024-01-01"},
                {"text": "beta", "session": "b", "date": "2024-02-01"},
                {"text": "gamma", "session": "c", "date": "2024-02-01"},
            ],
        )
        self.assertEqual(dates["e_conflict_date"], 1.0)
        self.assertEqual(dates["e_date_valid_rate"], 1.0)
        self.assertEqual(dates["e_date_span_days"], 31.0)

        contrast = evidence_features(
            "What happened?",
            [
                {
                    "text": "However, the file was moved.",
                    "session": "a",
                    "date": "2024-01-01",
                },
                {"text": "The file is in place.", "session": "b", "date": "2024-01-01"},
            ],
        )
        self.assertGreaterEqual(contrast["e_conflict_cue_count"], 1.0)
        self.assertEqual(contrast["e_conflict_cue"], 1.0)
        self.assertEqual(contrast["e_conflict_any"], 1.0)

    def test_date_features(self):
        dates = evidence_features(
            "alpha",
            [
                {"text": "alpha", "session": "a", "date": "2024-03-11"},
                {"text": "alpha", "session": "b", "date": "2024-03-01"},
                {"text": "alpha", "session": "c", "date": "bad"},
            ],
        )
        self.assertEqual(dates["e_date_valid_rate"], round(2 / 3, 6))
        self.assertEqual(dates["e_date_span_days"], 10.0)
        self.assertEqual(dates["e_date_monotonic"], 1.0)

        increasing = evidence_features(
            "alpha",
            [
                {"text": "alpha", "session": "a", "date": "2024-03-01"},
                {"text": "alpha", "session": "b", "date": "2024-03-11"},
            ],
        )
        self.assertEqual(increasing["e_date_monotonic"], 0.0)

    def test_answer_support_missing_and_refusal(self):
        supported = evidence_features(self.question, self.sources, self.answer)
        self.assertEqual(supported["a_empty"], 0.0)
        self.assertEqual(supported["a_nonempty"], 1.0)
        self.assertEqual(supported["a_support"], 1.0)
        self.assertEqual(supported["a_missing"], 0.0)
        self.assertEqual(supported["a_support_max"], 1.0)
        self.assertEqual(supported["a_number_support"], 1.0)
        self.assertEqual(supported["a_entity_support"], 1.0)
        self.assertGreater(supported["a_question_overlap"], 0.5)
        self.assertGreater(supported["a_token_count"], 0.0)

        unsupported = evidence_features(
            self.question,
            self.sources,
            "Zanzibar quantum pineapples dance furiously.",
        )
        self.assertEqual(unsupported["a_support"], 0.0)
        self.assertEqual(unsupported["a_missing"], 1.0)
        self.assertGreater(unsupported["a_unsupported_terms"], 0.0)
        self.assertEqual(unsupported["a_max_similarity"], 0.0)
        self.assertLess(unsupported["a_support_gain"], 0.0)

        refusal = evidence_features(self.question, self.sources, "I don't know.")
        self.assertEqual(refusal["a_is_refusal"], 1.0)
        self.assertEqual(refusal["a_refusal_or_empty"], 1.0)

        chinese_refusal = evidence_features(self.question, self.sources, "我不知道。")
        self.assertEqual(chinese_refusal["a_is_refusal"], 1.0)

        empty = evidence_features(self.question, self.sources, "")
        self.assertEqual(empty["a_empty"], 1.0)
        self.assertEqual(empty["a_is_refusal"], 0.0)
        self.assertEqual(empty["a_refusal_or_empty"], 1.0)

        hedging = evidence_features(self.question, self.sources, "Maybe Alice visited.")
        self.assertEqual(hedging["a_hedging"], 1.0)

    def test_answer_number_entity_and_negation_signals(self):
        question = "How many euros did Alice pay?"
        sources = [
            {"text": "Alice paid 42 euros.", "session": "s", "date": "2024-01-01"}
        ]
        correct = evidence_features(question, sources, "Alice paid 42 euros.")
        self.assertEqual(correct["a_number_support"], 1.0)
        self.assertEqual(correct["a_negation_mismatch"], 0.0)

        wrong_number = evidence_features(question, sources, "Alice paid 99 euros.")
        self.assertEqual(wrong_number["a_number_support"], 0.0)
        self.assertGreater(wrong_number["a_support"], 0.0)

        negated = evidence_features(question, sources, "Alice did not pay 42 euros.")
        self.assertEqual(negated["a_negation_mismatch"], 1.0)

        wrong_entity = evidence_features(question, sources, "Bob paid 42 euros.")
        self.assertLess(wrong_entity["a_entity_support"], 1.0)

    def test_chinese_bigram_tokens(self):
        from memo_field.evidence import _tokens

        tokens = _tokens("北京上海")
        for expected in ("北", "京", "上", "海", "北京", "京上", "上海"):
            self.assertIn(expected, tokens)
        self.assertEqual(len(tokens), 7)
        self.assertEqual(len(set(tokens)), 7)
        hashed = {token for token in tokens}
        self.assertIn("北京", hashed)

        repeated = _tokens("哈哈")
        self.assertEqual(repeated, ["哈", "哈", "哈哈"])
        self.assertEqual(len(set(repeated)), 2)

        result = evidence_features(
            "北京上海",
            [{"text": "北京上海", "session": "s", "date": "2024-01-01"}],
            "北京上海",
        )
        self.assertEqual(result["e_coverage"], 1.0)
        self.assertEqual(result["a_support"], 1.0)

    def test_labels_and_source_text_not_read_or_leaked(self):
        base = [
            {
                "text": "The zqxunique badge is on shelf 7.",
                "session": "s1",
                "date": "2024-01-01",
            }
        ]
        decorated = [
            {
                "text": "The zqxunique badge is on shelf 7.",
                "session": "s1",
                "date": "2024-01-01",
                "label": "correct",
                "gold": "shelf 7",
                "id": "beam_001",
                "cat": "information_extraction",
                "question_type": "fact",
            }
        ]
        plain = evidence_features("Where is the badge?", base)
        with_extras = evidence_features("Where is the badge?", decorated)
        self.assertEqual(plain, with_extras)
        rendered = json.dumps(with_extras)
        self.assertNotIn("zqxunique", rendered)
        self.assertNotIn("shelf", rendered)
        self.assertNotIn("beam_001", rendered)
        self.assertNotIn("correct", rendered)


if __name__ == "__main__":
    unittest.main()
