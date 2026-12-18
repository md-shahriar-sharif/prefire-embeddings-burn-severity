# Roadmap

Where the project is going next. Updated 2026-12-18.

## Next steps

1. **Run the full extraction.** Run the 15 export batches of `earthengine/05_full_extraction/full_extraction.js` (start with `GIANT` and one small batch), then build the analysis table:
   ```
   python python/05_full_pipeline/assemble_full_run.py --input-dir data/exports --fire-list data/fire_lists/fire_list_587.csv --out-dir data/processed
   ```
   Check `qc_summary.txt` and fix or drop flagged fires. Expected: about 290,000 points from 587 fires.
2. **Main models.** Random Forest and gradient boosting with four predictor sets (conventional, + weather, embedding, all), leave-one-fire-out on the 328 training fires.
3. **Temporal test.** Train on 2018–2021, predict the 154 fires from 2022–2024.
4. **Transfer test.** Predict the 105 Arizona–New Mexico fires, never used in training; check the level shift seen in the pilot.
5. **Recurrent neural network (advisor request).** LSTM/GRU on daily fire-weather sequences plus the static and AlphaEarth predictors; compared against the Random Forest baseline with the same validation.
6. **Interpretation.** Which predictors matter (permutation importance or SHAP), and where the embedding helps most.
7. **Paper draft.**

## Planned additions to the predictors

| Addition | Source | Why |
|---|---|---|
| Daily weather sequences (VPD, ERC, wind, fuel moisture) | gridMET | Input for the RNN: timing of dryness, not just its average |
| Climatic water deficit and 12-month VPD before the fire | TerraClimate / gridMET | Long-term drought stress; does AlphaEarth add skill beyond it? |
| Pre-fire fuels | LANDFIRE 2016 Remap | Fuels that predate every fire (the fuels in Earth Engine are from ~2023) |
| Burn date per point | MODIS MCD64A1 or VIIRS | Gives each point its own weather sequence |

## Open decisions

- Pre-fire fuels: LANDFIRE 2016 Remap, or only the LANDFIRE 2014 cover, height and type already extracted?
- High severity (RBR ≥ 298) as a co-primary outcome next to R²?
- Keep or drop the final hazard map?
- Submission timing and target journal.
