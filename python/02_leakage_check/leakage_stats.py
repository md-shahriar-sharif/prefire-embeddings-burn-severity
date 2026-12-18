"""
Leakage check statistics (step 2).

Does the year-before AlphaEarth embedding already "see" the fire?
For each fire, Earth Engine exported the mean embedding similarity inside the fire and in a
forest ring 0.5-2.5 km outside, for two year pairs:
    simPre  : year t-2 vs t-1 (both BEFORE the fire)  -> leak score  = ring - inside (should be ~0)
    simFire : year t-1 vs t   (ACROSS the fire)       -> fire score  = ring - inside (should be > 0)

Run from the repository root:
    python python/leakage/leakage_stats.py
Input : data/exports/step2_leakage_check.csv            (from earthengine/02_leakage_check/leakage_check.js)
        data/fire_lists/western_forest_only.csv          (to repeat the test on forest-only fires)
Output: results/02_leakage_check/leakage_stats.json
"""
import json
import numpy as np
import pandas as pd
from scipy import stats

d = pd.read_csv('data/exports/step2_leakage_check.csv')
d['leak'] = d.simPre_ring - d.simPre_in
d['fire'] = d.simFire_ring - d.simFire_in
rng = np.random.default_rng(1)


def boot_ci(x, B=10000):
    x = np.asarray(x)
    return np.percentile([rng.choice(x, len(x)).mean() for _ in range(B)], [2.5, 97.5]).round(4).tolist()


def summarise(s):
    early = s[s.doy < 152]                          # ignitions in April-May
    late = s[(s.doy >= 182) & (s.doy <= 273)]       # ignitions in July-September
    return {
        'n_fires': int(len(s)),
        'leak_median': round(float(s.leak.median()), 4),
        'leak_mean': round(float(s.leak.mean()), 4),
        'leak_wilcoxon_p': float(stats.wilcoxon(s.leak).pvalue),
        'early_n': int(len(early)), 'late_n': int(len(late)),
        'early_leak_mean': round(float(early.leak.mean()), 4),
        'early_leak_mean_95ci': boot_ci(early.leak),
        'early_vs_late_mannwhitney_p': float(stats.mannwhitneyu(early.leak, late.leak).pvalue),
        'leak_vs_ignition_day_spearman': [float(v) for v in stats.spearmanr(s.doy, s.leak)],
        'fire_signal_median': round(float(s.fire.median()), 4),
        'fire_signal_share_positive': round(float((s.fire > 0).mean()), 3),
        'fire_signal_wilcoxon_p_greater': float(stats.wilcoxon(s.fire, alternative='greater').pvalue),
        'fire_signal_by_region_median': s.groupby('region').fire.median().round(4).to_dict(),
    }


out = {'all_fires': summarise(d)}
fo = pd.read_csv('data/fire_lists/western_forest_only.csv')[['Event_ID', 'strict_frac']]
dd = d.merge(fo, on='Event_ID', how='left')
out['forest_only_fires'] = summarise(dd[dd.strict_frac >= 0.5])

json.dump(out, open('results/02_leakage_check/leakage_stats.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
