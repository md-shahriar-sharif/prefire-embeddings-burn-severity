# Data

| Folder | What is in it |
|---|---|
| `fire_lists/` | Fire inventories and the study fire list. `fire_list_587.csv` is the master list: one row per study fire with its role (train / test / transfer), ecoregion, export batch and ignition date. |
| `exports/` | Raw tables exported from Earth Engine. Large files are kept in Google Drive, not here (see `exports/README.md`). |
| `processed/` | Tables made by the Python scripts, e.g. model predictions. The full analysis table is rebuilt with `python/05_full_pipeline/assemble_full_run.py`. |
