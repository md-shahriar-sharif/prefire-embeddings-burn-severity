# Can a satellite AI's view of a forest predict how badly it will burn?

**Pre-fire foundation-model embeddings for predicting wildfire burn severity in western US forests**

Master's thesis project, Arizona State University · Md Shahriar Sharif

---

## The idea

[AlphaEarth Foundations](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_SATELLITE_EMBEDDING_V1_ANNUAL) (Google DeepMind) summarizes every 10 m patch of land, each year, as 64 numbers learned from many satellite and climate datasets.

This project asks: **if we take those 64 numbers from the year *before* a fire, do they predict how severely the forest will burn, better than the data fire scientists use today?**

- **What we predict:** burn severity (RBR, Relativized Burn Ratio) from Landsat, and whether a patch burned at high severity (RBR ≥ 298).
- **What we compare:** standard predictors (pre-fire greenness and moisture, terrain, forest structure, fire weather) with and without the AlphaEarth embedding.
- **Where:** 587 forest wildfires, 2018–2024, in 11 western US states.
- **How we test it:** every fire is predicted by a model that never saw it, plus a test on later years and a test on a new region.

## Results so far

**The year-before embedding does not "see" the fire.** Across 208 fires, the embedding before the fire changed the same inside and outside the burn (p = 0.17), while the fire itself was clearly detected in 88% of fires. So it is a fair pre-fire predictor.

**On 35 fires in 8 ecoregions, the embedding improves prediction on fires the model has never seen:**

| Predictors | R² (Random Forest) | High-severity AUC |
|---|---|---|
| Standard | 0.11 | 0.68 |
| Standard + fire weather | 0.16 | 0.71 |
| AlphaEarth only | 0.27 | 0.76 |
| **All combined** | **0.26** | **0.76** |

- Adding AlphaEarth: **+0.10 R²** (95% CI 0.05–0.15), better on **28 of 35 fires**. Gradient boosting agrees (+0.15).
- Accuracy was still rising with more training fires, which is why the study now uses 587 fires.
- Predicting a whole new region is harder: in Arizona–New Mexico the model ranks patches well but overestimates the overall level.

<p align="center">
  <img src="results/04_crossregion_pilot/cr_models.png" width="48%" alt="Model comparison on 35 pilot fires">
  <img src="results/01_fire_selection/west_map.png" width="40%" alt="Map of 587 study fires">
</p>

These are pilot results. The full analysis is in progress. See [`docs/roadmap.md`](docs/roadmap.md).

## Study design

| Group | Fires | Years | Used for |
|---|---|---|---|
| Training | 328 | 2018–2021 | Training and leave-one-fire-out testing |
| Temporal test | 154 | 2022–2024 | Does it work on later years? |
| Transfer test | 105 | 2018–2024 | Does it work in a new region (Arizona–New Mexico)? |

## Pipeline

```mermaid
flowchart LR
    A[Select<br>587 forest fires] --> B[Measure<br>burn severity<br>Landsat 8/9]
    B --> C[Describe<br>standard predictors<br>+ AlphaEarth]
    C --> D[Sample<br>≤ 500 points per fire<br>≥ 90 m apart]
    D --> E[Check<br>automatic QC flags]
    E --> F[Model and test<br>RF, GBM, RNN]
```

Earth Engine does the data work; Python does the cleaning, checks, models and figures.

## Repository layout

```
earthengine/                  Google Earth Engine scripts (JavaScript)
  01_fire_selection/          fire inventory, western counts, forest-only definition
  02_leakage_check/           does the year-before embedding contain the fire?
  03_pilot_5fires/            first pilot, 5 California fires
  04_crossregion_pilot/       35 fires across 8 ecoregions
  05_full_extraction/         all 587 fires, 15 export batches

python/                       analysis (run from the repository root)
  01_fire_selection/          study maps and fire counts
  02_leakage_check/           leakage statistics and figure
  03_pilot_5fires/            pilot models, feasibility tests (points per fire, PCA)
  04_crossregion_pilot/       thinning, models, evaluation, learning curve, figures
  05_full_pipeline/           assemble_full_run.py: stack, clean, thin and QC the full export

data/                         fire lists, Earth Engine exports, processed tables
results/                      tables and figures, numbered like the code
docs/
  progress_log.md             detailed methods, numbers and decisions
  roadmap.md                  next steps and open decisions
CHANGELOG.md                  short record of every update
```

## How to run

**Earth Engine.** Open a script from `earthengine/` in the [Code Editor](https://code.earthengine.google.com), click **Run**, then start the exports in the **Tasks** tab. Files go to Google Drive; put them in `data/exports/`.

**Python** (3.10 or newer):
```
pip install -r requirements.txt
python python/02_leakage_check/leakage_stats.py
python python/05_full_pipeline/assemble_full_run.py --input-dir data/exports --fire-list data/fire_lists/fire_list_587.csv --out-dir data/processed
```
Run every script from the repository root. Large Earth Engine exports are not stored here; see [`data/exports/README.md`](data/exports/README.md).

## Data sources

- **Fires:** MTBS burned-area boundaries (USGS / USDA Forest Service)
- **Burn severity and pre-fire indices:** Landsat 8/9 Collection 2 Level 2
- **Embedding:** AlphaEarth Foundations annual satellite embeddings, `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`
- **Forest structure and type:** LANDFIRE 2014 (v1.4.0) EVC, EVH, EVT
- **Terrain:** USGS 3DEP 10 m
- **Fire weather:** gridMET (ERC, VPD, wind)
- **Regions:** EPA Level III ecoregions, US Census TIGER state boundaries

## Status

| Stage | Status |
|---|---|
| 01 Fire selection | ✅ Done: 587 forest fires |
| 02 Leakage check | ✅ Done: no leakage |
| 03 5-fire pilot | ✅ Done |
| 04 35-fire cross-region pilot | ✅ Done |
| 05 Full extraction and QC | 🔄 Scripts ready, extraction next |
| 06 Main models, temporal and transfer tests | ⏳ Next |
| 07 RNN on daily fire weather | ⏳ Planned |

Updates are logged in [`CHANGELOG.md`](CHANGELOG.md).
