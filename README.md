# KSR Leaderboard

Live site: https://dideass.github.io/ksr-leaderboard/

KSR (Knowledge, Science, Reasoning) ranks language models on those three things only.

## Design

KSR measures knowledge, science, and reasoning. Some scientific evaluations use a documented agent harness or code execution; tool permission is specified per benchmark. Other benchmarks remain no-tool.

One model appears once. A missing score stays blank — it is not a zero, a penalty, or a guess.

## Benchmarks

Weights are frozen and sum to 100%. No single board is above 15%.

**HLE-Diamond (15%)** — [AA](https://artificialanalysis.ai/evaluations/hle-diamond). 1,000 revised knowledge and reasoning questions, including 272 image questions; no tools.

**CritPt v2 (15%)** — [AA](https://artificialanalysis.ai/evaluations/critpt-v2). 70 revised physics challenges, with offline code execution.

**Terminal-Bench-Science (10%)** — [Vals](https://www.vals.ai/benchmarks/terminal-bench-science). Scientific workflows evaluated with a terminal agent.

**GDP.pdf (10%)** — [AA](https://artificialanalysis.ai/evaluations/gdp-pdf). Professional document reasoning across 10 domains. AA's All-pass score over 100 tasks × 5 attempts: every criterion must pass. Each model answers in one turn without tools or browsing, receiving extracted document text plus page images when supported. Criterion Mean Pass and GDPval are different metrics and are not used. Repeated attempts share tasks, so KSR does not fabricate a confidence interval from 500 independent trials.

**MysteryMechanism (10%)** — [Vals](https://www.vals.ai/benchmarks/mysterymechanism). Recover mathematical relationships using a shell and bounded experiments.

**LiveBench 2.0 Reasoning (10%)** — [LiveBench](https://livebench.ai/). Reasoning category of the 2026-11-06 release.

**AA-Omniscience v1.1 (10%)** — [AA](https://artificialanalysis.ai/evaluations/omniscience). Knowledge with a hallucination penalty, on the revised 3,000-question set.

**ARC-AGI-2 (10%)** — [ARC Prize](https://arcprize.org/leaderboard). Visual grid puzzles that test new-pattern reasoning. Official verified chain-of-thought, no tools; custom / synthesis / Kaggle systems are excluded.

**LiveBench 2.0 Data Analysis (5%)** — [LiveBench](https://livebench.ai/). Data analysis category of the 2026-11-06 release.

**AA Long Context Reasoning v1.1 (5%)** — [AA](https://artificialanalysis.ai/evaluations/artificial-analysis-long-context-reasoning). Finding and combining evidence across a long context: 100 questions × 3 repeats, no tools.

## Ranking

The ranking method is adapted from [AIHOT](https://aihot.virxact.com/leaderboard/rules): models only meet when both have a real score on the same benchmark; those pairwise outcomes are then fit into one global ability.

KSR keeps that idea, with frozen benchmark weights and a frozen set of anchor models so the scale stays comparable over time. Equal scores or overlapping published intervals count as a tie. The published KSR score is the model's average predicted win rate against the other anchors, not a weighted average of raw percentages.

A model gets an official rank only if it covers enough of the basket (at least 40% of the weight, 5 benchmarks, 3 dimensions, and both a knowledge/science board and a novel/synthesis board). GDP.pdf belongs to context reasoning and the novel/synthesis entry group. Thin evidence still appears as a row, without a total.

Version 4.1.0 replaces the reference anchors with twelve model families from twelve providers, each covering at least 80% of the benchmark weight in the 2026-12-06 snapshot. Version 4.0 introduced the benchmark basket and benchmark-specific agent tool permissions. Ranks follow published KSR scores descending, with entity ID breaking exact ties. Scores exclude anchor self-comparisons. The scoring revision is `bt-2026-12-06-diverse-anchors-v4.1`. Scores across revisions are not directly comparable.

## Build

```powershell
python -m pip install -e .
ksr update
ksr build
```

`ksr update` reads local snapshots only. Use `ksr refresh --build` to download new snapshots.

AA refresh reads the complete catalog loaded by the public website, rather than only its initially selected chart models. The catalog must contain measured GDP.pdf rows with canonical `gdpPdf` token records; failed or incomplete downloads must not be presented as a successful refresh. Standard `HTTP_PROXY` / `HTTPS_PROXY` settings are respected.

AA measurements for deprecated endpoints remain eligible. The lifecycle flag is separate from explicit data deletion. Coverage checks protect each configured AA benchmark during both refresh and offline ingest.

See [MAINTENANCE.md](MAINTENANCE.md) for the current source contracts, validation checklist, generated-site synchronization, and publishing steps. Future agents should read [AGENTS.md](AGENTS.md) before updating.
