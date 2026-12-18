# Changelog

A short record of every update. Newest first. Details and all numbers are in [`docs/progress_log.md`](docs/progress_log.md).

## 2026-12-18 — Repository cleaned up
- Code, results and docs reorganized into numbered stages (`01_fire_selection` → `05_full_pipeline`).
- New README with the study summary, results so far, pipeline and how to run each step.
- Added [`docs/roadmap.md`](docs/roadmap.md) with next steps and open decisions.

## 2026-11-30 — Advisor asked for a recurrent neural network (RNN)
- Plan: an LSTM/GRU on daily fire-weather sequences (VPD, ERC, wind, fuel moisture) combined with the static and AlphaEarth predictors. See the roadmap. Not built yet.
- Also planned: pre-fire drought predictors (climatic water deficit, 12-month VPD).

## 2026-11-18 — Progress meeting
- Presented the leakage check, the 35-fire pilot, the 587-fire western study design and the full pipeline.

## 2026-11-17 — Full-run data pipeline
- `earthengine/05_full_extraction/full_extraction.js`: all 587 forest-only fires in 15 batches (a separate batch for the 7 largest fires).
  - The unburned reference ring now skips other burns (fixes the Sheep Fire offset of 137).
  - Points that burned in another fire from 5 years before to 1 year after are removed.
  - Added LANDFIRE 2014 cover, height and vegetation type, and clear-image counts for QC.
- `python/05_full_pipeline/assemble_full_run.py`: stacks the batch exports, cleans, thins to ≥ 90 m and ≤ 500 points per fire, labels train / test / transfer, writes a QC report. Tested on the 35-fire export (17,500 points; flagged Sheep).
- Found that the LANDFIRE fuel layers available in Earth Engine are from about 2023, after most fires, so they are not used (leakage risk). Open decision.

## 2026-11-03 — Sample size, feasibility tests, cross-region pilot
- 1,644 western MTBS wildfires; **587 forest-only fires** (California alone: 98).
- Feasibility: accuracy levels off at ~400–800 points per fire (cap 500); 16 PCA components keep full accuracy.
- Leakage check repeated on 171 forest-only fires: no leak (p = 0.29).
- Cross-region pilot, 35 fires in 8 ecoregions: R² 0.16 → 0.26 with the embedding (+0.10, 95% CI 0.05–0.15), better on 28 of 35 fires; high-severity AUC 0.71 → 0.76.

## 2026-10-21 — Resolution and model details documented
- The 5-fire pilot used AlphaEarth without averaging to 30 m and without 90 m spacing; both fixed from the cross-region pilot on.

## 2026-10-19 — Inventory, leakage check, 5-fire pilot
- Fire inventory: 123 California and 125 Arizona–New Mexico forest fires.
- Leakage check, 208 fires: no leak (median ≈ 0, p = 0.17); fire detected in 88%.
- 5-fire pilot: embedding R² 0.19 vs conventional 0.03 on held-out fires.
