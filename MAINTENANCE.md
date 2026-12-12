# Maintaining KSR

Read `AGENTS.md`, `config/index.v1.json`, and `config/sources.json` first. The JSON manifests define the maintained basket and adapters. Historical commits are not instructions for the current project.

## Current basket and source contracts

Version 4.1.0, scoring revision `bt-2026-12-06-diverse-anchors-v4.1`, retains professional document reasoning at 10% and uses the 2026-12-06 diverse anchor set. Keep the existing anchors, effort-first family selection, and missing-score policy. Agentic tools are eligible only for the benchmarks explicitly allowing them. Order ranks by published KSR score descending, with entity ID breaking exact ties. Anchor self-comparison remains excluded.

| Benchmark ID | Weight | Source | Contract |
| --- | --- | --- | --- |
| `hle_diamond` | 15% | AA | 1,000 questions, images where supported, no tools |
| `critpt_v2` | 15% | AA | 70 revised physics tasks × 5 repeats, offline code execution |
| `terminal_bench_science` | 10% | Vals | Scientific terminal workflows, agent harness |
| `gdp_pdf` | 10% | AA | All-pass, 100 tasks × 5 attempts, native document inputs, no tools |
| `aa_omniscience_v11` | 10% | AA | Revised 3,000-question signed index; existing floor-zero transform |
| `aa_lcr` | 5% | AA | v1.1, 100 questions × 3 repeats, no tools |
| `mysterymechanism` | 10% | Vals | 222 mechanisms; shell and bounded experiments |
| `livebench_reasoning` | 10% | LiveBench | 2.0 release 2026-11-06 reasoning |
| `livebench_data_analysis` | 5% | LiveBench | Same 2.0 release, data analysis |
| `arc_agi_2` | 10% | ARC Prize | Verified CoT, semi-private 120 tasks; no custom/tool systems |

### GDP.pdf ingestion

The source is `https://artificialanalysis.ai/evaluations/gdp-pdf`. The evaluation page exposes an initial chart selection, while AA's homepage publishes the full-catalog manifest. `ksr refresh` follows that manifest with the same decoding used by the site's browser loader, joins the official evaluation endpoints by model ID, and freezes the normalized full catalog at `data/frozen/aa_measurements.json`. The decoder dependency is `cryptography`; no account credential is involved. The manifest asset path and key change over time and must be discovered from the page, never hardcoded.

The evaluation endpoints supply HLE-Diamond, CritPt v2, AA-LCR and AA-Omniscience v1.1. Each imported score requires the corresponding endpoint's published `tokenCounts`; where the full catalog provides the score, verify equality. Legacy snapshots use the configured canonical token-count key. Keep `deprecated` and `deleted` separate: a deprecated endpoint's published measurement remains eligible, while an explicitly deleted row is excluded. The current GDP.pdf field mapping is:

- Public score: `gdpPdfAllPass`, a proportion from 0 to 1.
- Frozen score and benchmark ID: `gdp_pdf`.
- Measurement provenance: the GDP.pdf endpoint's `tokenCounts`, frozen unchanged in `evaluation_measurements.gdp_pdf` alongside its score, model ID and source URL. Legacy snapshots use `canonicalEvalTokenCounts.gdpPdf`.
- Input capability: `inputModalityImage` (frozen as `input_modality_image`). True means extracted text plus rendered page images; false means extracted text only.
- Metric: an attempt passes only if every atomic criterion passes. Use neither `macroCriterionPassRate` nor GDPval Elo. Do not mix AA and Surge implementations.
- Sample size metadata: 500 attempts, grouped within 100 tasks. `estimate_interval: false` avoids treating those attempts as independent. Leave unpublished intervals blank.
- Judge: GPT-5.6 Luna medium in the September 2026 AA protocol. Verify the upstream methodology on authorized refreshes; revise metadata and scoring revision if the actual protocol changes.

GDP.pdf belongs to `context_reasoning` and `novel_or_synthesis`, not the knowledge/science entry group. A model missing GDP.pdf keeps a blank; its 10% is neither transferred nor penalized.

## Full refresh

Only download when the user requests a source refresh. From the repository root:

```powershell
python -m pip install -e .
ksr refresh --build
ksr doctor
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
Copy-Item -Path artifacts/site/* -Destination docs -Recurse -Force
python scripts/verify_site.py docs
git diff --check
```

If the entry-point executable is not on PATH, use `$env:PYTHONPATH = 'src'` and `python -m ksr_index` in place of `ksr`. HTTP downloads respect the user's standard proxy environment; do not delete or hardcode their proxy settings.

Check these results before committing:

1. All five remote sources (LiveBench, AA, two Vals boards, ARC) were downloaded. Every enabled source in `data/state/sources.json` has status `ok`, zero consecutive failures, and a recent check time. Ingest failures can retain old observations, so a successful process exit alone is insufficient.
2. Inspect all five AA benchmark counts. New v4 benchmark guards use the independent November 2026 baseline: HLE-Diamond and CritPt v2 >= 100, Omniscience v1.1 >= 150, LCR >= 350, and GDP.pdf >= 50 measured configurations. The AA source requires >= 800 observations and retains an 85% drop guard. These are distinct protocols, not reduced guards for old versions. Investigate coverage losses; never lower guards to make a failing refresh pass.
3. Inspect new names across sources. Add identity overrides to `data/manual/model_aliases.csv` when inference would split one family or join distinct models. Never select a configuration because its score is higher.
4. Review `artifacts/data/manifest.json` and `ranking.json`: ten active benchmarks, total weight 100%, method ready, frozen anchors present, expected entry groups, no retired source rows. Verify source protocols and per-benchmark tool permissions.
5. Add a truthful release entry to `config/changelog.json`, then rebuild. A basket, protocol, or scoring change also requires an index version/scoring revision update. Ordinary fresh scores on the same protocol do not require changing anchors or weights.
6. Synchronize `docs/` from the final `artifacts/site/`, preserving `docs/.nojekyll`. Verify the benchmark headers, model detail score/source links, and release history in the generated page. Assert that ranked rows have non-increasing public scores and that HTML rows agree with the JSON export. Do not hand-edit generated HTML/JSON.

`ksr update` re-ingests local frozen files and prunes retired sources; `ksr build` only renders the saved observation store. After changing source or benchmark manifests, run `ksr update` or `ksr refresh --build` before relying on `ksr build`.

After changing parser semantics, increment `INGEST_SCHEMA_VERSION` in `pipeline.py` so unchanged file hashes do not skip reparsing. The September 6 repair reconstructed the frozen AA snapshot from the complete September 5 local catalog, separating lifecycle flags; it was an offline repair, not a new source refresh. Historical cached exports can help diagnose a regression, but must never override the active benchmark contracts.

## Publishing

Commit the source/configuration changes, frozen snapshots, manual identity overrides, saved state, documentation, and synchronized `docs/` together. Keep temporary downloads and generated work outside the tracked tree. Do not rewrite Git history to clean a current release.

When the user requests a push, push the reviewed commit to the configured remote. A push to `main` triggers `.github/workflows/pages.yml`; the workflow tests and rebuilds offline from the committed state, then publishes `artifacts/site/`. Verify the workflow result and the live page's version before reporting deployment complete.
