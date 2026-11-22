from __future__ import annotations

import json
import unittest

from ksr_index.adapters.artificial_analysis import ArtificialAnalysisHtmlAdapter
from ksr_index.adapters.base import AliasRegistry, FetchResult
from ksr_index.adapters.vals import ValsLeaderboardAdapter


class FrontierSourceTests(unittest.TestCase):
    def test_vals_agent_harness_column_does_not_shift_score(self):
        source = {"id": "vals_test", "benchmark_id": "terminal_bench_science",
                  "benchmark_version": "v1", "score_column": 3, "tool_mode": "agentic",
                  "protocol_hash": "vals-test", "url": "https://example.test"}
        data = (b'<table><tbody><tr><td>1</td><th><a href="/models/openai_gpt-6.2-astra">'
                b'GPT-6.2 Astra</a></th><td>Mini-SWE-agent</td><td>71.43%</td>'
                b'<td>$11.08</td></tr></tbody></table>')
        rows = ValsLeaderboardAdapter(source, AliasRegistry([])).parse(
            FetchResult("vals_test", data, "text/html", "2026-11-22T00:00:00Z", 200))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].family_id, "openai/gpt-6.2-astra")
        self.assertEqual(rows[0].raw_score, 71.43)
        self.assertEqual(rows[0].tool_mode, "agentic")

    def test_aa_new_fields_require_canonical_token_keys(self):
        source = {"id": "aa", "url": "https://example.test", "score_fields": {
            "hle_diamond": {"field": "hle_diamond", "version": "v1", "token_key": "hleDiamond"},
            "critpt_v2": {"field": "critpt_v2", "version": "v2", "token_key": "critptAgentic",
                          "tool_mode": "code_execution"}}}
        row = {"name": "GPT-6 Astra (Max)", "slug": "gpt-6-astra", "releaseDate": "2026-09-01",
               "creator": {"slug": "openai"}, "hleDiamond": 0.6, "critptAgentic": 0.7,
               "canonicalEvalTokenCounts": {"critptAgentic": {}}}
        data = json.dumps({"models": [row]}).encode()
        rows = ArtificialAnalysisHtmlAdapter(source, AliasRegistry([])).parse(
            FetchResult("aa", data, "application/json", "2026-11-22T00:00:00Z", 200))
        self.assertEqual([(r.benchmark_id, r.raw_score, r.tool_mode) for r in rows],
                         [("critpt_v2", 0.7, "code_execution")])


if __name__ == "__main__":
    unittest.main()
