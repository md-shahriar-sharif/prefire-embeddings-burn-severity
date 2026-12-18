"""
STEP 6 — Assemble, quality-check and thin the Earth Engine exports.

Input : the 'full_*.csv' files exported by earthengine/05_full_extraction/full_extraction.js
        + fire_list_587.csv (one row per study fire: role, ecoregion, batch, ...)
Output: analysis_table.parquet (or .csv.gz)  one row per sample point, ready for modelling
        qc_by_fire.csv                        one row per fire with checks and flags
        qc_summary.txt                        short report to read first

Usage:
    python python/05_full_pipeline/assemble_full_run.py --input-dir data/exports --fire-list data/fire_lists/fire_list_587.csv --out-dir data/processed

Steps:
 1. read and stack all batch files
 2. drop points with missing values or impossible severity values
 3. thin each fire to points at least 90 m apart, at most 500 per fire (random, reproducible)
 4. attach fire information (role: train / test / transfer, ecoregion, year, ignition day)
 5. per-fire quality checks and flags
"""
import argparse, glob, os, sys
import numpy as np
import pandas as pd

CORE = ['RBR', 'NBR_pre', 'NDVI_pre', 'NDMI_pre', 'elev', 'slope', 'northness', 'eastness']
EMB = [f'A{i:02d}' for i in range(64)]
WEATHER = ['erc', 'vpd', 'vs']
RBR_LIMITS = (-500, 2000)          # values outside are treated as artefacts (clouds, snow, water)


def thin(g, spacing, cap, rng):
    """Greedy random thinning: keep points at least `spacing` metres apart, at most `cap`."""
    lat0 = g['lat'].mean()
    x = (g['lon'].values - g['lon'].mean()) * 111320 * np.cos(np.deg2rad(lat0))
    y = (g['lat'].values - lat0) * 110540
    cell = {}
    keep = []
    for i in rng.permutation(len(g)):
        cx, cy = int(x[i] // spacing), int(y[i] // spacing)
        ok = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in cell.get((cx + dx, cy + dy), ()):
                    if (x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2 < spacing ** 2:
                        ok = False
                        break
                if not ok: break
            if not ok: break
        if ok:
            cell.setdefault((cx, cy), []).append(i)
            keep.append(i)
            if len(keep) >= cap:
                break
    return g.iloc[sorted(keep)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input-dir', required=True)
    ap.add_argument('--fire-list', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--pattern', default='full_*.csv')
    ap.add_argument('--spacing', type=float, default=90)
    ap.add_argument('--cap', type=int, default=500)
    ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    rep = []

    # 1. read
    files = sorted(glob.glob(os.path.join(a.input_dir, a.pattern)))
    if not files:
        sys.exit(f'No files matching {a.pattern} in {a.input_dir}')
    parts = []
    for fn in files:
        t = pd.read_csv(fn)
        t['source_file'] = os.path.basename(fn)
        parts.append(t)
        print(f'read {os.path.basename(fn)}: {len(t):,} points, {t.Event_ID.nunique()} fires')
    d = pd.concat(parts, ignore_index=True)
    fl = pd.read_csv(a.fire_list)
    rep.append(f'Files read: {len(files)}; raw points: {len(d):,}; fires with data: {d.Event_ID.nunique()} of {len(fl)} in the fire list')

    missing_cols = [c for c in CORE + EMB + ['Event_ID', 'lon', 'lat'] if c not in d.columns]
    if missing_cols:
        sys.exit(f'Missing required columns: {missing_cols}')
    unexpected = sorted(set(d.Event_ID) - set(fl.Event_ID))
    if unexpected:
        rep.append(f'WARNING: {len(unexpected)} fires in the data are not in the fire list (dropped): {", ".join(unexpected[:10])}{" ..." if len(unexpected) > 10 else ""}')
        d = d[d.Event_ID.isin(fl.Event_ID)]

    raw_n = d.groupby('Event_ID').size()

    # 2. clean
    n0 = len(d)
    d = d.dropna(subset=CORE + EMB)
    n_na = n0 - len(d)
    bad = (d.RBR < RBR_LIMITS[0]) | (d.RBR > RBR_LIMITS[1])
    n_bad = int(bad.sum())
    d = d[~bad]
    rep.append(f'Dropped {n_na:,} points with missing values and {n_bad:,} with RBR outside {RBR_LIMITS}')
    for c in WEATHER:
        if c in d.columns and d[c].isna().any():
            rep.append(f'WARNING: {d[d[c].isna()].Event_ID.nunique()} fires have no {c} value')

    # 3. thin
    rng = np.random.default_rng(a.seed)
    d = pd.concat([thin(g, a.spacing, a.cap, rng) for _, g in d.groupby('Event_ID', sort=True)],
                  ignore_index=True)
    rep.append(f'After thinning to >= {a.spacing:.0f} m apart and <= {a.cap} per fire: {len(d):,} points, {d.Event_ID.nunique()} fires')

    # 4. attach fire information
    d = d.merge(fl, on='Event_ID', how='left', suffixes=('', '_fire'))
    d['high_severity'] = (d.RBR >= 298).astype(np.int8)

    # 5. per-fire QC
    g = d.groupby('Event_ID')
    qc = pd.DataFrame({
        'n_raw': raw_n,
        'n_final': g.size(),
        'dnbr_offset': g['dnbr_offset'].first() if 'dnbr_offset' in d else np.nan,
        'rbr_mean': g.RBR.mean(),
        'share_high': g.high_severity.mean(),
        'n_pre_median': g['n_pre'].median() if 'n_pre' in d else np.nan,
        'n_post_median': g['n_post'].median() if 'n_post' in d else np.nan,
        'erc': g['erc'].first() if 'erc' in d else np.nan,
    })
    qc = fl.merge(qc, left_on='Event_ID', right_index=True, how='left')
    qc['n_final'] = qc.n_final.fillna(0).astype(int)
    flags = []
    for _, r in qc.iterrows():
        f = []
        if r.n_final == 0: f.append('NO_DATA')
        elif r.n_final < 100: f.append('FEW_POINTS')
        if pd.notna(r.dnbr_offset) and abs(r.dnbr_offset) > 100: f.append('BIG_OFFSET')
        if pd.notna(r.n_pre_median) and r.n_pre_median < 2: f.append('FEW_PRE_LOOKS')
        if pd.notna(r.n_post_median) and r.n_post_median < 2: f.append('FEW_POST_LOOKS')
        if r.n_final > 0 and pd.isna(r.erc): f.append('NO_WEATHER')
        flags.append(';'.join(f))
    qc['flags'] = flags
    qc.to_csv(os.path.join(a.out_dir, 'qc_by_fire.csv'), index=False)

    # summary
    rep.append('')
    rep.append('Fires and points by role (final table):')
    rep.append(d.groupby('role').agg(fires=('Event_ID', 'nunique'), points=('RBR', 'size'),
                                     high_share=('high_severity', 'mean')).round(3).to_string())
    rep.append('')
    rep.append('Fires by ecoregion:')
    rep.append(d.groupby('ecoregion').Event_ID.nunique().sort_values(ascending=False).to_string())
    rep.append('')
    flagged = qc[qc['flags'] != '']
    rep.append(f'Fires with a flag: {len(flagged)} of {len(qc)}')
    for k in ['NO_DATA', 'FEW_POINTS', 'BIG_OFFSET', 'FEW_PRE_LOOKS', 'FEW_POST_LOOKS', 'NO_WEATHER']:
        n = qc['flags'].str.contains(k).sum()
        if n: rep.append(f'  {k}: {n}')
    nodata = qc[qc['flags'].str.contains('NO_DATA')]
    if len(nodata):
        rep.append('')
        rep.append('Fires with no data, by batch (a whole batch missing = that export has not been added yet):')
        rep.append(nodata.groupby('batch').size().rename('fires_missing').to_frame()
                   .join(qc.groupby('batch').size().rename('fires_in_batch')).to_string())
    other = flagged[~flagged['flags'].str.contains('NO_DATA')]
    if len(other):
        rep.append('')
        rep.append('Other flagged fires (check these):')
        rep.append(other[['Event_ID', 'Incid_Name', 'batch', 'n_final', 'dnbr_offset', 'flags']].round(1).to_string(index=False))

    out = os.path.join(a.out_dir, 'analysis_table')
    try:
        d.to_parquet(out + '.parquet', index=False)
        out += '.parquet'
    except Exception:
        d.to_csv(out + '.csv.gz', index=False, compression='gzip')
        out += '.csv.gz'
    rep.append('')
    rep.append(f'Wrote {out}')
    txt = '\n'.join(rep)
    open(os.path.join(a.out_dir, 'qc_summary.txt'), 'w').write(txt)
    print(txt)


if __name__ == '__main__':
    main()
