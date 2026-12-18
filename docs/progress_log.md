# Progress log

Detailed methods, numbers and decisions, in the order the work was done. `CHANGELOG.md` has the short version.

## Fire inventory (Oct 19; Earth Engine, MTBS, LANDFIRE EVC v1.4 forest mask ≥ 50%)
Wildfire + Wildland Fire Use; prescribed fires excluded. Region by centroid (California state; EPA L3 ecoregion 23 for AZ–NM).

| Year | CA forest | CA all MTBS | AZ–NM forest |
|---|---|---|---|
| 2018 | 22 | 50 | 18 |
| 2019 | 7 | 30 | 29 |
| 2020 | 35 | 79 | 15 |
| 2021 | 26 | 37 | 17 |
| 2022 | 14 | 21 | 12 |
| 2023 | 18 | 29 | 28 |
| 2024 | 1 | 4 | 6 |
| Total | 123 | 250 | 125 |

- Go/no-go passed (123 CA forest fires vs 50 needed).
- MTBS lag for 2024 (4 CA fires in the Earth Engine copy).

## Leakage check of the year-before AlphaEarth embedding (Oct 19)
The Earth Engine catalog says each layer summarizes one calendar year but does not state whether input imagery outside that year is used. The collection covers 2017–2024 (2025 only in the GCS bucket).

Method (208 forest fires, 2019–2024): per fire, compare forest pixels ≥ 150 m inside the perimeter with a forest ring 0.5–2.5 km outside (other burns masked).
- leak = (similarity t−2→t−1 in ring) − (same inside); fire signal = same for t−1→t (positive control).

Results (`python/02_leakage_check/leakage_stats.py`):
- Leak median ≈ 0.000 (mean −0.0001); Wilcoxon p = 0.17.
- April–May fires (24, all AZ–NM): mean −0.001 (95% CI −0.0033 to 0.0013); vs July–September (141) Mann–Whitney p = 0.57.
- Leak vs ignition day: Spearman ρ = 0.12 (p = 0.09), opposite direction to leakage.
- Fire signal median 0.040, positive in 88% (p < 1e-30). Any leak ≤ ~4% of the fire signal.
- Forest-only subset (171 fires): leak median −0.0008 (p = 0.29); early vs late p = 0.16; fire signal 0.034, positive in 87%.
- Side finding: fire signal weaker in AZ–NM (0.015) than CA (0.062), consistent with AlphaEarth under-detecting low-severity surface fire (Knezevic et al. 2026).
- Conclusion: keep t−1 as main predictor; t−2 as sensitivity analysis.

## 5-fire pilot (Oct 19)
Walker 2019, Sheep 2020, Hog 2020, Tamarack 2021, French 2021.
- RBR from Landsat 8/9 mean composites Jun 1–Sep 30 before and after; offset from a 180 m unburned ring. RBR = (dNBR − offset)/(NBR_pre + 1.001).
- 8,153 forest points; conventional = pre-fire NBR/NDVI/NDMI, elevation, slope, northness, eastness; embedding = 64 AlphaEarth bands (year before).
- Random Forest (300 trees, min leaf 5, max_features 0.33), leave-one-fire-out: R² conventional 0.03, embedding 0.19, hybrid 0.18; AUC 0.65 / 0.71 / 0.71. Gradient boosting: −0.05 / 0.10 / 0.11. Embedding better on 4 of 5 fires.
- Pilot limitations fixed later: AlphaEarth not averaged to 30 m; no 90 m spacing.

## Western expansion and forest-only definition (Nov 3)
Professor's concern: ~250 fires (really 123 CA training fires) may be too few.
- 1,644 MTBS wildfires 2018–2024 in WA, OR, CA, ID, MT, WY, NV, UT, CO, AZ, NM.
- Forest only: LANDFIRE tree cover ≥ 10% AND EVT not woodland/savanna (excluded EVT: 3016, 3017, 3019, 3025, 3049, 3059, 3115, 3116, 3119, 3202, 3203, 3008, 3029, 3112, 3113, 3118, 3201, 3266, 3111, 3062, 3114, 3230); ponderosa pine kept; fire kept if ≥ 50% qualifies.

| Definition | All West | AZ–NM (transfer) | Rest: train 2018–21 / test 2022–23 / 2024 | California |
|---|---|---|---|---|
| Loose (tree cover) | 688 | 124 | 564: 397 / 161 / 6 | 123 |
| **Forest only** | **587** | **105** | **482: 328 / 150 / 4** | **98** |
| Closed forest (≥ 40% cover) | 343 | 48 | 295: 193 / 102 / 0 | 65 |

Forest-only by state: CA 98, ID 84, AZ 79, MT 76, OR 71, WA 56, NM 54, CO 34, UT 21, WY 12, NV 2.

## Feasibility tests on the 5-fire pilot (Nov 3)
- Points per fire: embedding R² 0.11 (50) → 0.17 (400) → 0.18 (800) → 0.19 (all) → cap 500 per fire.
- PCA of embeddings (inside folds): 2 → −0.05, 4 → 0.06, 8 → 0.14, 16 → 0.18, 32 → 0.19, 64 → 0.19; 16 components = 91% variance.
- Between-fire share of RBR variance in the pilot: 1.1%.

## Cross-region pilot, 35 fires in 8 ecoregions (Nov 3)
Fixes: AlphaEarth averaged 10 → 30 m on the Landsat grid; forest-only mask; gridMET ERC/VPD/wind (31 days from ignition); 500 points per fire ≥ 90 m apart (17,500 points).

Leave-one-fire-out:
| Set | RF R² | RF AUC | GBM R² | Within-fire R² | Between-fire r |
|---|---|---|---|---|---|
| Conventional | 0.107 | 0.680 | 0.091 | 0.038 | 0.56 |
| + weather | 0.163 | 0.706 | 0.090 | 0.072 | 0.66 |
| Embedding | 0.267 | 0.758 | 0.250 | 0.143 | 0.79 |
| All | 0.264 | 0.763 | 0.241 | 0.161 | 0.75 |

- All − (conventional + weather): RF +0.10 (95% CI 0.05–0.15), GBM +0.15 (0.07–0.24); better on 28 of 35 fires.
- High severity (RBR ≥ 298, 33% of points): AUC +0.06 (0.03–0.09); PR-AUC 0.50 → 0.59 (+0.09, 0.05–0.14).
- Leave-one-region-out r, conventional + weather → all: Middle Rockies 0.27 → 0.46; Southern Rockies 0.09 → 0.41; Idaho Batholith 0.13 → 0.31; Klamath 0.35 → 0.35; Northern Rockies 0.37 → 0.31; Cascades 0.32 → 0.26; Sierra Nevada 0.49 → 0.39; AZ–NM 0.15 → 0.13 (observed mean RBR 61 vs predicted 223).
- Learning curve (GBM): with embedding −0.13 / −0.02 / 0.15 / 0.16 / 0.21 at 4 / 8 / 14 / 21 / 28 fires; without −0.29 / −0.27 / −0.08 / −0.01 / 0.04.
- QC: AZ–NM fires very low severity (~2% high); Sheep offset 137 (ring overlapped another 2020 fire).

## Full-run data pipeline (Nov 17; built, not yet run)
- `earthengine/05_full_extraction/full_extraction.js`: 587 fires in 15 batches (CA_1 47, CA_2 47, ID_1 42, ID_2 42, AZ_1 40, AZ_2 39, MT_1 38, MT_2 38, OR_1 35, OR_2 35, WA 56, NM 52, CO 34, UT_WY_NV 35, GIANT 7). Offset ring excludes other burns; reburn mask (other MTBS burns from 5 years before to 1 year after); LANDFIRE 2014 EVC/EVH/EVT; n_pre/n_post; gridMET; AlphaEarth year before averaged to 30 m; 1,000 points per fire.
- `python/05_full_pipeline/assemble_full_run.py`: stack, clean (RBR −500 to 2,000), thin ≥ 90 m / ≤ 500 per fire, label roles, QC flags. Tested on the 35-fire export (flagged Sheep).
- Open decision — pre-fire fuels: LANDFIRE fuels in Earth Engine (community catalog, LF v2.4.0 ≈ 2023) post-date most fires → leakage. Plan: LF 2016 Remap; fallback LF 2014 cover/height/type.

## Progress meeting (Nov 18)
- Presented: leakage check, 35-fire pilot result, western expansion to 587 fires, the full pipeline, a data preview and the QC check.
- Questions raised for the advisor: pre-fire fuels (LANDFIRE 2016 Remap vs 2014 structure), high severity as a co-primary outcome, dropping the hazard map, December vs January submission.

## Advisor request: recurrent neural network (Nov 30; planned, not built)
- Idea: replace the 31-day average fire weather with a **daily sequence** (gridMET VPD, ERC, wind, 100-h and 1,000-h fuel moisture), e.g. 180 days before ignition to 31 days after.
- Model: two branches. An LSTM/GRU reads the daily sequence; dense layers read the static predictors (indices, terrain, LANDFIRE, 64 AlphaEarth bands); combined to predict RBR.
- Same validation as the main models (leave-one-fire-out, temporal test, transfer test), compared against the Random Forest baseline, with and without AlphaEarth.
- Limitation: gridMET is ~4 km, so points in one fire share nearly the same sequence (~587 distinct sequences). Mitigations: a small network (1 layer, 16–32 units, dropout); end each point's sequence on its own burn day (MODIS MCD64A1 or VIIRS burn date).
- Related idea (inspired by A. Park Williams's work on fuel aridity): add pre-fire drought stress, e.g. TerraClimate climatic water deficit and 12-month VPD, and test whether AlphaEarth still adds skill beyond long-term dryness.

## Repository reorganized (Dec 18)
- Scripts renamed and grouped by stage (`01_fire_selection` … `05_full_pipeline`) in both `earthengine/` and `python/`; results grouped the same way. Paths inside the scripts updated; slide-only figure scripts removed.
