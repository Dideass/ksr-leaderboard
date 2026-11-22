from __future__ import annotations

import unittest
from dataclasses import replace
from unittest.mock import patch

import numpy as np

from scipy.special import expit

from ksr_index.config import load_index_config
from ksr_index.consensus import score_consensus, select_model_observations

from helpers import observation


class ConsensusScoringTests(unittest.TestCase):
    def setUp(self):
        self.config = load_index_config("config/index.v1.json")
        self.anchor_ids = self.config.settings["anchors"][:6]
        self.benchmarks = [
            "hle_diamond",
            "critpt_v2",
            "livebench_reasoning",
            "livebench_data_analysis",
            "aa_omniscience_v11",
        ]

    def model_rows(self, family_id: str, score: float):
        return [
            replace(observation(
                benchmark_id,
                score,
                model_id=family_id.replace("/", "-"),
                family_id=family_id,
                provider=family_id.split("/", 1)[0],
            ), tool_mode=self.config.benchmarks[benchmark_id].allowed_tool_modes[0])
            for benchmark_id in self.benchmarks
        ]

    def complete_fixture(self):
        rows = []
        for index, anchor in enumerate(self.anchor_ids):
            rows.extend(self.model_rows(anchor, 45 + index * 5))
        rows.extend(self.model_rows("lab/model-high", 86))
        rows.extend(self.model_rows("lab/model-low", 34))
        return rows

    def test_fixed_single_index_weights_sum_to_one(self):
        self.assertAlmostEqual(
            sum(spec.weight_index for spec in self.config.active()), 1.0
        )
        self.assertTrue(all(spec.weight_index <= 0.15 for spec in self.config.active()))

    def test_v3_basket_is_exact_and_aa_native_share_is_explicit(self):
        active = {spec.id: spec for spec in self.config.active()}
        self.assertEqual(
            set(active),
            {
                "hle_diamond", "terminal_bench_science", "gdp_pdf", "critpt_v2",
                "mysterymechanism", "livebench_reasoning",
                "livebench_data_analysis", "aa_lcr",
                "aa_omniscience_v11", "arc_agi_2",
            },
        )
        self.assertTrue(
            all(
                abs(round(spec.weight_index * 100) / 100 - spec.weight_index) < 1e-12
                and abs((spec.weight_index * 100) % 5) < 1e-9
                for spec in active.values()
            )
        )
        self.assertAlmostEqual(
            sum(active[benchmark_id].weight_index for benchmark_id in {
                "critpt_v2", "aa_lcr", "aa_omniscience_v11", "gdp_pdf"
            }),
            0.40,
        )

    def test_one_family_appears_once_and_order_recovers_signal(self):
        result = score_consensus(self.complete_fixture(), self.config)
        ranked = [row for row in result.rows if row.status == "ranked"]
        self.assertEqual(len({row.entity_id for row in result.rows}), len(result.rows))
        high = next(row for row in ranked if row.entity_id == "lab/model-high")
        low = next(row for row in ranked if row.entity_id == "lab/model-low")
        self.assertLess(high.rank, low.rank)
        self.assertGreater(high.point, low.point)
        self.assertEqual(result.diagnostics["missing_policy"], "no_imputation_no_penalty_no_weight_transfer")

    def test_highest_reasoning_effort_wins_without_score_peeking(self):
        medium = observation(
            "hle_diamond", 99, family_id="lab/model", effort="medium", source_id="medium"
        )
        high = observation(
            "hle_diamond", 61, family_id="lab/model", effort="high", source_id="high"
        )
        selected = select_model_observations([medium, high], self.config)
        chosen = selected["lab/model"]["hle_diamond"]
        self.assertEqual(chosen.observation.reasoning_effort, "high")
        self.assertAlmostEqual(chosen.score, 61.0)

    def test_tool_use_requires_explicit_benchmark_permission(self):
        agent = replace(observation("critpt_v2", 61, family_id="lab/model"), tool_mode="code_execution")
        document = replace(observation("gdp_pdf", 80, family_id="lab/model"), tool_mode="code_execution")
        self.config.benchmarks["critpt_v2"] = replace(
            self.config.benchmarks["critpt_v2"], allowed_tool_modes=("none",)
        )
        self.assertEqual(select_model_observations([agent, document], self.config), {})
        self.config.benchmarks["critpt_v2"] = replace(
            self.config.benchmarks["critpt_v2"], allowed_tool_modes=("code_execution",)
        )
        selected = select_model_observations([agent, document], self.config)
        self.assertIn("critpt_v2", selected["lab/model"])
        self.assertNotIn("gdp_pdf", selected["lab/model"])

    def test_rank_follows_published_score_when_anchor_transform_reverses_order(self):
        anchor = self.anchor_ids[-1]

        def fitted(entities, comparisons, sigma):
            values = {anchor: 1.0, "lab/model-high": 1.01}
            return np.array([values.get(e, 0.0) for e in entities]), np.eye(len(entities))

        with patch("ksr_index.consensus._fit_bradley_terry", side_effect=fitted):
            result = score_consensus(self.complete_fixture(), self.config)
        ranked = [row for row in result.rows if row.status == "ranked"]
        target = next(row for row in ranked if row.entity_id == anchor)
        challenger = next(row for row in ranked if row.entity_id == "lab/model-high")
        self.assertLess(target.latent_ability, challenger.latent_ability)
        self.assertGreater(target.point, challenger.point)
        self.assertLess(target.rank, challenger.rank)
        self.assertEqual([row.point for row in ranked], sorted(
            (row.point for row in ranked), reverse=True
        ))

    def test_missing_benchmark_stays_blank_and_model_is_not_ranked(self):
        rows = self.complete_fixture()
        rows.append(
            observation(
                "hle_diamond",
                95,
                family_id="lab/one-benchmark-only",
                model_id="one-benchmark-only",
            )
        )
        result = score_consensus(rows, self.config)
        profile = next(
            row for row in result.rows if row.entity_id == "lab/one-benchmark-only"
        )
        self.assertEqual(profile.status, "insufficient")
        self.assertIsNone(profile.point)
        self.assertFalse(profile.components["livebench_reasoning"]["observed"])
        self.assertIsNone(profile.components["livebench_reasoning"]["score"])
        self.assertAlmostEqual(profile.coverage, 0.15)

    def test_full_coverage_is_high_confidence(self):
        benches = [spec.id for spec in self.config.active()]

        def all_benches(family_id: str, score: float):
            return [
                replace(observation(
                    benchmark_id,
                    score,
                    model_id=family_id.replace("/", "-"),
                    family_id=family_id,
                    provider=family_id.split("/", 1)[0],
                ), tool_mode=self.config.benchmarks[benchmark_id].allowed_tool_modes[0])
                for benchmark_id in benches
            ]

        rows = []
        for index, anchor in enumerate(self.anchor_ids):
            rows.extend(all_benches(anchor, 45 + index * 5))
        rows.extend(all_benches("lab/complete", 92))
        result = score_consensus(rows, self.config)
        complete = next(row for row in result.rows if row.entity_id == "lab/complete")
        self.assertEqual(complete.status, "ranked")
        self.assertAlmostEqual(complete.coverage, 1.0)
        self.assertEqual(complete.observed_benchmarks, len(benches))
        self.assertEqual(complete.confidence, "high")

    def test_anchor_score_excludes_self_comparison(self):
        result = score_consensus(self.complete_fixture(), self.config)
        anchors = [
            row
            for row in result.rows
            if row.entity_id in self.anchor_ids and row.latent_ability is not None
        ]
        target = next(row for row in anchors if row.entity_id == self.anchor_ids[-1])
        others = [row for row in anchors if row.entity_id != target.entity_id]
        expected = 100.0 * sum(
            float(expit(target.latent_ability - row.latent_ability))
            for row in others
        ) / len(others)
        self.assertAlmostEqual(target.point, expected, places=6)
        buggy = (
            100.0
            * (
                0.5
                + sum(
                    float(expit(target.latent_ability - row.latent_ability))
                    for row in others
                )
            )
            / (len(others) + 1)
        )
        self.assertGreater(abs(target.point - buggy), 0.05)


if __name__ == "__main__":
    unittest.main()
