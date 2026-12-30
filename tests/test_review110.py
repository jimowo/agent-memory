import copy
import json
import unittest
from collections import Counter

from benchmarks.review110 import (
    BASELINES,
    MODES,
    REQUIRED,
    STRATEGIES,
    build_row,
    join_by_id,
    load_routes,
    review_rows,
)
from benchmarks.route101 import MODES as ROUTE_MODES
from benchmarks.route101 import best, load, metric


def pseudo_route(item, picks=None):
    """Build a minimal route row whose choices all match the given picks."""
    picks = {key: best([item]) for key in STRATEGIES} | (picks or {})
    ref = BASELINES[item["name"]]
    return {
        "id": item["id"],
        "cat": item["cat"],
        "ref": ref,
        "picks": picks,
        "delta": {
            key: round(item["scores"][mode] - item["scores"][ref], 6)
            for key, mode in picks.items()
        },
    }


class TestReview110(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()
        cls.routes = load_routes()
        cls.rows = review_rows(cls.data, cls.routes)
        cls.by_id = {r["id"]: r for r in cls.rows}
        cls.data_by_id = {r["id"]: r for r in cls.data}
        cls.route_by_id = {r["id"]: r for r in cls.routes}

    def test_modes_reused(self):
        self.assertEqual(MODES, ROUTE_MODES)

    def test_coverage_order_and_json(self):
        rows = self.rows
        self.assertEqual(len(rows), 1940)
        ids = [r["id"] for r in rows]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(set(ids)), 1940)
        self.assertEqual(set(ids), set(self.data_by_id))
        self.assertEqual(set(ids), set(self.route_by_id))
        self.assertEqual(
            Counter(r["name"] for r in rows), {"beam": 400, "locomo": 1540}
        )
        self.assertEqual(
            Counter(r["name"] for r in rows), Counter(r["name"] for r in self.data)
        )
        for row in rows:
            self.assertTrue(all(key in row for key in REQUIRED))
            self.assertEqual(row["name"] in BASELINES, True)
            self.assertEqual(set(row["scores"]), set(MODES))
            self.assertIsInstance(row["ties"], list)
            self.assertIsInstance(row["losers"], list)
            self.assertIsInstance(row["gain"], float)
            self.assertIsInstance(row["cascade_delta"], float)
            self.assertIsInstance(row["safe_delta"], float)
            json.dumps(row)

    def test_baselines_best_ties_gain_losers(self):
        for row in self.rows:
            item = self.data_by_id[row["id"]]
            name = row["name"]
            ref = "graph" if name == "beam" else "default"
            self.assertEqual(row["ref"], ref)
            self.assertEqual(row["ref"], BASELINES[name])
            self.assertEqual(row["ref"], self.route_by_id[row["id"]]["ref"])
            self.assertEqual(row["cat"], item["cat"])

            scores = item["scores"]
            base = scores[ref]
            top = max(scores[m] for m in MODES)
            self.assertEqual(row["scores"], {m: float(scores[m]) for m in MODES})
            self.assertAlmostEqual(row["gain"], top - base, places=6)
            self.assertGreaterEqual(row["gain"], 0.0)
            self.assertEqual(row["losers"], [m for m in MODES if scores[m] < base])
            self.assertEqual(ref in row["losers"], False)

            winner = best([item])
            self.assertEqual(row["best"], winner)
            ties = [m for m in MODES if scores[m] == top]
            self.assertEqual(row["ties"], ties)
            self.assertIn(winner, ties)
            tied_costs = [item["cost"][m] for m in ties]
            self.assertEqual(item["cost"][winner], min(tied_costs), row["id"])
            # No top-score mode may be excluded from ties; losers are strict.
            self.assertTrue(all(m not in row["losers"] for m in ties))

        beam_refs = {r["ref"] for r in self.rows if r["name"] == "beam"}
        locomo_refs = {r["ref"] for r in self.rows if r["name"] == "locomo"}
        self.assertEqual(beam_refs, {"graph"})
        self.assertEqual(locomo_refs, {"default"})

    def test_strategy_choices_and_deltas(self):
        for row in self.rows:
            route = self.route_by_id[row["id"]]
            item = self.data_by_id[row["id"]]
            base = item["scores"][row["ref"]]
            self.assertEqual(row["cascade"], route["picks"]["cascade"])
            self.assertEqual(row["safe"], route["picks"]["safe"])
            self.assertAlmostEqual(
                row["cascade_delta"],
                item["scores"][route["picks"]["cascade"]] - base,
                places=6,
            )
            self.assertAlmostEqual(
                row["safe_delta"],
                item["scores"][route["picks"]["safe"]] - base,
                places=6,
            )
            for key in STRATEGIES:
                mode = route["picks"][key]
                self.assertIn(mode, MODES)
                expected = item["scores"][mode] - base
                self.assertLessEqual(
                    abs(expected - route["delta"][key]), 1e-6, (row["id"], key)
                )

    def test_improvement_recovery_and_bidirectional(self):
        beam = [r for r in self.rows if r["name"] == "beam"]
        locomo = [r for r in self.rows if r["name"] == "locomo"]

        # BEAM: 142 questions can improve over Graph; LoCoMo: 79 can recover.
        # Ties may swap ``best`` to a cheaper route without any score gain,
        # so improvement is counted by strict positive gain (ref not tied at
        # the top), never by ``best != ref`` alone.
        self.assertEqual(sum(r["gain"] > 0 for r in beam), 142)
        self.assertEqual(sum(r["gain"] > 0 for r in locomo), 79)
        self.assertEqual(sum(r["ref"] not in r["ties"] for r in beam), 142)
        self.assertEqual(sum(r["ref"] not in r["ties"] for r in locomo), 79)
        for row in self.rows:
            item = self.data_by_id[row["id"]]
            expected_best = best([item])
            self.assertEqual(row["best"], expected_best)
            self.assertEqual(
                self.route_by_id[row["id"]]["picks"]["oracle"],
                expected_best,
                row["id"],
            )
            if row["ref"] in row["ties"]:
                # A tie at the top is not an improvement over the baseline.
                self.assertEqual(row["gain"], 0.0, row["id"])
                self.assertAlmostEqual(
                    row["scores"][row["best"]],
                    row["scores"][row["ref"]],
                    places=12,
                )
        # Some rows do pick a cheaper route on a tie while gaining nothing.
        tie_swaps = [r for r in beam if r["best"] != r["ref"] and r["gain"] == 0]
        self.assertTrue(tie_swaps)
        self.assertEqual(
            sum(r["best"] != r["ref"] for r in beam),
            sum(r["gain"] > 0 for r in beam) + len(tie_swaps),
        )

        # Graph vs default gains and losses in both directions.
        beam_default = [
            r for r in beam if r["scores"]["default"] > r["scores"]["graph"]
        ]
        beam_graph = [r for r in beam if r["scores"]["graph"] > r["scores"]["default"]]
        self.assertEqual(len(beam_default), 92)
        self.assertEqual(len(beam_graph), 137)
        locomo_graph = [
            r for r in locomo if r["scores"]["graph"] > r["scores"]["default"]
        ]
        locomo_default = [
            r for r in locomo if r["scores"]["default"] > r["scores"]["graph"]
        ]
        self.assertEqual(len(locomo_graph), 68)
        self.assertEqual(len(locomo_default), 212)
        # The default route beats Graph on some and loses on others, and the
        # reverse comparison holds too: bidirectional in both suites.
        self.assertTrue(beam_default and beam_graph)
        self.assertTrue(locomo_graph and locomo_default)
        # Complement: tie rows have neither sign.
        self.assertEqual(
            len(beam),
            len(beam_default)
            + len(beam_graph)
            + sum(r["scores"]["default"] == r["scores"]["graph"] for r in beam),
        )
        self.assertEqual(
            len(locomo),
            len(locomo_graph)
            + len(locomo_default)
            + sum(r["scores"]["default"] == r["scores"]["graph"] for r in locomo),
        )

    def test_cascade_and_safe_reversals(self):
        beam = [r for r in self.rows if r["name"] == "beam"]
        locomo = [r for r in self.rows if r["name"] == "locomo"]

        beam_cascade_loss = [r for r in beam if r["cascade_delta"] < 0]
        locomo_cascade_loss = [r for r in locomo if r["cascade_delta"] < 0]
        self.assertEqual(len(beam_cascade_loss), 48)
        self.assertEqual(len(locomo_cascade_loss), 26)
        # Order-preserving check: report BEAM first, then LoCoMo.
        self.assertEqual([len(beam_cascade_loss), len(locomo_cascade_loss)], [48, 26])
        for r in beam_cascade_loss:
            self.assertEqual(
                r["cascade"],
                self.route_by_id[r["id"]]["picks"]["cascade"],
            )
            self.assertLess(r["cascade_delta"], 0.0)

        beam_safe_loss = [r for r in beam if r["safe_delta"] < 0]
        locomo_safe_loss = [r for r in locomo if r["safe_delta"] < 0]
        self.assertEqual(len(beam_safe_loss), 12)
        self.assertEqual(len(locomo_safe_loss), 1)
        self.assertEqual([len(beam_safe_loss), len(locomo_safe_loss)], [12, 1])
        for r in locomo_safe_loss:
            self.assertEqual(r["safe"], "graph")

    def test_raw_delta_criterion_matches_metric(self):
        # The review keeps raw differences and the original strict ``< 0``
        # comparison; rounded display deltas must not change loss counts.
        for name, ref, cascade_losses, safe_losses in (
            ("beam", "graph", 48, 12),
            ("locomo", "default", 26, 1),
        ):
            rows = [r for r in self.data if r["name"] == name]
            cascade = [self.route_by_id[r["id"]]["picks"]["cascade"] for r in rows]
            safe = [self.route_by_id[r["id"]]["picks"]["safe"] for r in rows]
            self.assertEqual(metric(rows, cascade, ref)["losses"], cascade_losses)
            self.assertEqual(metric(rows, safe, ref)["losses"], safe_losses)
            visible = [r for r in self.rows if r["name"] == name]
            self.assertEqual(
                sum(r["cascade_delta"] < 0 for r in visible), cascade_losses
            )
            self.assertEqual(sum(r["safe_delta"] < 0 for r in visible), safe_losses)
            # Event-ordering float noise is a strict negative in the raw
            # metric but displays as 0.0 when rounded to six decimals; such
            # rows must stay counted as losses without naming any question.
            if name == "beam":
                near_zero = [
                    r
                    for r in visible
                    if round(r["cascade_delta"], 6) == 0 and r["cascade_delta"] < 0
                ]
                self.assertTrue(near_zero)
                self.assertEqual(
                    sum(r["cascade_delta"] < 0 for r in near_zero),
                    len(near_zero),
                )

    def test_non_finite_values_rejected(self):
        item = {
            "id": "beam_x_2",
            "name": "beam",
            "cat": "abstention",
            "scores": {
                "classic": 0.5,
                "graph": 0.25,
                "default": 0.0,
                "enhanced": 0.0,
                "rc": 0.75,
            },
            "cost": {m: 1.0 for m in MODES},
        }
        route = pseudo_route(item)
        for bad_value in (float("nan"), float("inf"), float("-inf")):
            bad_delta = copy.deepcopy(route)
            bad_delta["delta"]["cascade"] = bad_value
            with self.assertRaises(ValueError):
                build_row(item, bad_delta)
            bad_scores = copy.deepcopy(item)
            bad_scores["scores"]["rc"] = bad_value
            with self.assertRaises(ValueError):
                build_row(bad_scores, pseudo_route(item))

    def test_event_ordering_and_partial_credit_not_binary(self):
        ordering = [
            r for r in self.rows if r["name"] == "beam" and r["cat"] == "event_ordering"
        ]
        self.assertEqual(len(ordering), 40)
        values = []
        for row in ordering:
            item = self.data_by_id[row["id"]]
            self.assertEqual(
                row["scores"],
                {m: float(item["scores"][m]) for m in MODES},
            )
            values.extend(row["scores"].values())
            # Every recorded gain/delta must equal the raw partial score
            # difference, not a binarized indicator.
            self.assertAlmostEqual(
                row["gain"],
                max(row["scores"].values()) - row["scores"]["graph"],
                places=6,
            )
        fractional = [v for v in values if 0.0 < v < 1.0]
        non_half = [v for v in fractional if v not in (0.5,)]
        self.assertTrue(fractional, "expected partial-credit event ordering scores")
        self.assertTrue(non_half, "expected Kendall-style non-binary scores")
        self.assertTrue(any(v not in (0.0, 0.5, 1.0) for v in values))
        # Some recorded delta is fractional, i.e. gains cannot be represented
        # as an all-or-nothing improvement.
        fractional_deltas = [
            abs(v)
            for row in ordering
            for v in (row["gain"], row["cascade_delta"], row["safe_delta"])
            if 0.0 < abs(v) < 1.0
        ]
        self.assertTrue(
            any(v not in (0.5,) for v in fractional_deltas),
            "expected fractional non-binary gains or deltas",
        )
        # Overall BEAM partial credit: non-binary scores occur across modes.
        beam_non_binary = [
            r
            for r in self.rows
            if r["name"] == "beam"
            and any(v not in (0.0, 0.5, 1.0) for v in r["scores"].values())
        ]
        self.assertTrue(beam_non_binary)

    def test_reject_matching_truncation_and_invalid_cost(self):
        with self.assertRaisesRegex(ValueError, "incomplete paired suites"):
            review_rows(
                self.data[:2], [self.route_by_id[r["id"]] for r in self.data[:2]]
            )
        first = self.data[0]
        route = self.route_by_id[first["id"]]
        with self.assertRaisesRegex(ValueError, "mismatched question"):
            build_row(first, {**route, "id": "wrong"})
        for value in (-1, float("inf"), float("nan"), True):
            item = copy.deepcopy(first)
            item["cost"]["graph"] = value
            with self.assertRaisesRegex(ValueError, "invalid route cost"):
                build_row(item, route)

    def test_id_join_errors(self):
        head = self.data[:2]
        routes = [pseudo_route(item) for item in head]

        # Missing id on the route side.
        with self.assertRaises(ValueError):
            join_by_id(head, routes[:1])
        # Extra id on the route side.
        with self.assertRaises(ValueError):
            join_by_id(head[:1], routes)
        # Duplicate id on either side.
        with self.assertRaises(ValueError):
            join_by_id(head + [copy.deepcopy(head[0])], routes)
        with self.assertRaises(ValueError):
            join_by_id(head, routes + [copy.deepcopy(routes[0])])
        # Missing or invalid id field.
        with self.assertRaises(ValueError):
            join_by_id([{"name": "beam"}], [{"id": "beam_1_0"}])
        with self.assertRaises(ValueError):
            join_by_id(head, [{"id": ""}])
        # Non-dict rows are rejected.
        with self.assertRaises(ValueError):
            join_by_id(["not-a-row"], routes)

    def test_no_positional_pairing(self):
        # Reordering the route file must not change any joined result.
        reversed_rows = review_rows(self.data, list(reversed(self.routes)))
        self.assertEqual(reversed_rows, self.rows)

        # Swapping ids of two rows with definitely different categories must
        # fail even though ids remain unique and positions still line up.
        info = [(i, self.data_by_id[r["id"]]["cat"]) for i, r in enumerate(self.routes)]
        first_i, first_cat = info[0]
        other_i = next(i for i, cat in info[1:] if cat != first_cat)
        swapped = copy.deepcopy(self.routes)
        swapped[first_i]["id"], swapped[other_i]["id"] = (
            swapped[other_i]["id"],
            swapped[first_i]["id"],
        )
        with self.assertRaises(ValueError):
            review_rows(self.data, swapped)

        # Even with matching categories and internally consistent deltas, the
        # oracle pick must equal best([item]); replacing it with another
        # zero-score route must be rejected.
        tampered = copy.deepcopy(self.routes)
        target = None
        for route in tampered:
            item = self.data_by_id[route["id"]]
            oracle = route["picks"]["oracle"]
            if item["scores"][oracle] == 0.0:
                continue
            zero = next(
                (m for m in MODES if m != oracle and item["scores"][m] == 0.0),
                None,
            )
            if zero is not None:
                target = (route, item, zero)
                break
        self.assertIsNotNone(target)
        route, item, zero = target
        route["picks"]["oracle"] = zero
        route["delta"]["oracle"] = round(
            item["scores"][zero] - item["scores"][route["ref"]], 6
        )
        with self.assertRaises(ValueError):
            review_rows(self.data, tampered)

        renamed = copy.deepcopy(self.routes)
        renamed[0]["id"] = renamed[0]["id"] + "_x"
        with self.assertRaises(ValueError):
            review_rows(self.data, renamed)

    def test_ties_prefer_lower_cost_then_mode_order(self):
        base_scores = {
            "classic": 1.0,
            "graph": 1.0,
            "default": 0.5,
            "enhanced": 0.25,
            "rc": 0.0,
        }
        item = {
            "id": "beam_x_0",
            "name": "beam",
            "cat": "event_ordering",
            "scores": dict(base_scores),
            "cost": {
                "classic": 2.0,
                "graph": 1.0,
                "default": 1.0,
                "enhanced": 1.0,
                "rc": 1.0,
            },
        }
        route = pseudo_route(item)
        row = build_row(item, route)
        self.assertEqual(row["ties"], ["classic", "graph"])
        self.assertEqual(row["best"], "graph")
        self.assertEqual(row["ref"], "graph")
        self.assertEqual(row["gain"], 0.0)
        self.assertEqual(row["losers"], ["default", "enhanced", "rc"])

        tied_cost = copy.deepcopy(item)
        tied_cost["cost"]["classic"] = 1.0
        row2 = build_row(tied_cost, pseudo_route(tied_cost))
        self.assertEqual(row2["ties"], ["classic", "graph"])
        self.assertEqual(row2["best"], "classic")

        partial = copy.deepcopy(item)
        partial["scores"]["rc"] = 1.0
        partial["cost"]["rc"] = 0.5
        row3 = build_row(partial, pseudo_route(partial))
        self.assertEqual(row3["ties"], ["classic", "graph", "rc"])
        self.assertEqual(row3["best"], "rc")
        self.assertEqual(row3["scores"]["rc"], 1.0)
        self.assertEqual(row3["gain"], 0.0)

    def test_strategy_validation_rejects_inconsistent_delta(self):
        item = {
            "id": "beam_x_1",
            "name": "beam",
            "cat": "abstention",
            "scores": {
                "classic": 0.5,
                "graph": 0.25,
                "default": 0.0,
                "enhanced": 0.0,
                "rc": 0.75,
            },
            "cost": {m: 1.0 for m in MODES},
        }
        route = pseudo_route(item)
        row = build_row(item, route)
        self.assertEqual(row["best"], "rc")
        self.assertEqual(row["ref"], "graph")
        self.assertEqual(row["gain"], 0.5)
        self.assertEqual(row["losers"], ["default", "enhanced"])

        bad = copy.deepcopy(route)
        bad["delta"]["cascade"] += 0.01
        with self.assertRaises(ValueError):
            build_row(item, bad)

        bad_ref = copy.deepcopy(route)
        bad_ref["ref"] = "default"
        with self.assertRaises(ValueError):
            build_row(item, bad_ref)


if __name__ == "__main__":
    unittest.main()
