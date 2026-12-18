"""
Generates stats_data.json — full statistics payload for the Statistics section.
Covers:
  - Descriptive stats (mean, median, mode, SD, IQR, range, percentiles) overall + per group
  - Coefficient of variation per theme group
  - 95% confidence intervals (t-based) for the main measure + per group
  - Bootstrap 95% CI for median (skewed value column)
  - Permutation test: buyer-intent themes vs non-buyer themes
  - t-test: % values in satisfaction vs barriers themes
  - ANOVA: value across all 12 themes
  - Sampling demonstration: sample mean distribution for n=30 and n=300
  - Normality: D'Agostino test on value column
  - Skewness & kurtosis per unit group
  - Linear trend: year vs value for purchase-intent buyers
"""

import pandas as pd, numpy as np, json, math
from scipy import stats as sp

CLEAN = r"c:\IBM\Black_Friday_Trends_in_Romania_clean.csv"
OUT   = r"c:\IBM\stats_data.json"

df = pd.read_csv(CLEAN)
rng = np.random.default_rng(42)

result = {}

# ═══════════════════════════════════════════════════════════════════
# 1. OVERALL DESCRIPTIVE STATS  (value column, % rows only)
# ═══════════════════════════════════════════════════════════════════
pct = df[df["unit"] == "%"]["value"].dropna()
all_v = df["value"].dropna()

def descriptive(s, label):
    s = s.astype(float)
    n = len(s)
    mn, mx = float(s.min()), float(s.max())
    q1 = float(s.quantile(0.25)); q3 = float(s.quantile(0.75))
    sk, kt = float(sp.skew(s)), float(sp.kurtosis(s))
    return {
        "label": label, "n": n,
        "mean":   round(float(s.mean()), 3),
        "median": round(float(s.median()), 3),
        "mode":   round(float(s.mode().iloc[0]), 3) if len(s.mode()) else None,
        "std":    round(float(s.std()), 3),
        "var":    round(float(s.var()), 3),
        "iqr":    round(q3 - q1, 3),
        "range":  round(mx - mn, 3),
        "min":    round(mn, 3),
        "max":    round(mx, 3),
        "q1":     round(q1, 3),
        "q3":     round(q3, 3),
        "p5":     round(float(s.quantile(0.05)), 3),
        "p10":    round(float(s.quantile(0.10)), 3),
        "p25":    round(q1, 3),
        "p75":    round(q3, 3),
        "p90":    round(float(s.quantile(0.90)), 3),
        "p95":    round(float(s.quantile(0.95)), 3),
        "skewness":  round(sk, 4),
        "kurtosis":  round(kt, 4),
        "skew_label": "Right-skewed" if sk > 0.5 else "Left-skewed" if sk < -0.5 else "Symmetric",
    }

result["desc_overall_pct"]  = descriptive(pct,   "All % values")
result["desc_overall_all"]  = descriptive(all_v, "All values (mixed units)")

# ═══════════════════════════════════════════════════════════════════
# 2. DESCRIPTIVE PER THEME  (% rows only)
# ═══════════════════════════════════════════════════════════════════
pct_df = df[df["unit"] == "%"]
per_theme = []
for theme, grp in pct_df.groupby("theme"):
    s = grp["value"].dropna().astype(float)
    if len(s) < 2: continue
    cv = round(float(s.std() / s.mean() * 100), 2) if s.mean() != 0 else None
    per_theme.append({
        "theme": theme, "n": len(s),
        "mean":   round(float(s.mean()), 2),
        "median": round(float(s.median()), 2),
        "std":    round(float(s.std()), 2),
        "min":    round(float(s.min()), 2),
        "max":    round(float(s.max()), 2),
        "cv_pct": cv,  # coefficient of variation
        "cv_label": "Very consistent (CV<15%)" if cv and cv < 15
                    else "Consistent (CV 15-30%)" if cv and cv < 30
                    else "Variable (CV 30-60%)" if cv and cv < 60
                    else "Highly variable (CV>60%)",
    })
per_theme.sort(key=lambda x: x["mean"], reverse=True)
result["desc_per_theme"] = per_theme

# ═══════════════════════════════════════════════════════════════════
# 3. DESCRIPTIVE PER UNIT GROUP  (skew + kurtosis)
# ═══════════════════════════════════════════════════════════════════
per_unit = []
for unit, grp in df.groupby("unit"):
    s = grp["value"].dropna().astype(float)
    if len(s) < 3: continue
    sk = float(sp.skew(s)); kt = float(sp.kurtosis(s))
    per_unit.append({
        "unit": unit, "n": int(len(s)),
        "mean":   round(float(s.mean()), 3),
        "median": round(float(s.median()), 3),
        "std":    round(float(s.std()), 3),
        "skewness": round(sk, 4),
        "kurtosis": round(kt, 4),
        "skew_label": "Right-skewed" if sk > 0.5 else "Left-skewed" if sk < -0.5 else "Symmetric",
        "kurt_label": "Leptokurtic (heavy tails)" if kt > 1 else "Platykurtic (light tails)" if kt < -1 else "Mesokurtic (normal-like)",
    })
per_unit.sort(key=lambda x: abs(x["skewness"]), reverse=True)
result["desc_per_unit"] = per_unit

# ═══════════════════════════════════════════════════════════════════
# 4. 95% CONFIDENCE INTERVALS  (t-based, % rows)
# ═══════════════════════════════════════════════════════════════════
def t_ci(s, conf=0.95):
    s = s.dropna().astype(float)
    n = len(s); m = float(s.mean()); se = float(s.sem())
    t_crit = sp.t.ppf((1 + conf) / 2, df=n - 1)
    return {"n": n, "mean": round(m, 3),
            "se": round(se, 3),
            "lower": round(m - t_crit * se, 3),
            "upper": round(m + t_crit * se, 3),
            "margin": round(t_crit * se, 3)}

result["ci_overall_pct"] = t_ci(pct)

ci_per_theme = []
for t_row in per_theme:
    s = pct_df[pct_df["theme"] == t_row["theme"]]["value"]
    if len(s) < 2: continue
    ci = t_ci(s)
    ci["theme"] = t_row["theme"]
    ci_per_theme.append(ci)
result["ci_per_theme"] = ci_per_theme

# ═══════════════════════════════════════════════════════════════════
# 5. BOOTSTRAP 95% CI FOR MEDIAN  (% rows — skewed)
# ═══════════════════════════════════════════════════════════════════
n_boot = 5000
boot_medians = [float(np.median(rng.choice(pct.values, size=len(pct), replace=True)))
                for _ in range(n_boot)]
boot_medians.sort()
lo_idx = int(0.025 * n_boot); hi_idx = int(0.975 * n_boot)
result["bootstrap_median_ci"] = {
    "observed_median": round(float(pct.median()), 3),
    "boot_lower":  round(boot_medians[lo_idx], 3),
    "boot_upper":  round(boot_medians[hi_idx], 3),
    "n_bootstrap": n_boot,
    "n_data":      int(len(pct)),
    # histogram of boot distribution (20 bins)
    "hist": np.histogram(boot_medians, bins=20)[0].tolist(),
    "edges": [round(e, 2) for e in np.histogram(boot_medians, bins=20)[1].tolist()],
}

# ═══════════════════════════════════════════════════════════════════
# 6. NORMALITY TEST  (D'Agostino on % values)
# ═══════════════════════════════════════════════════════════════════
stat_norm, p_norm = sp.normaltest(pct)
result["normality_test"] = {
    "test":      "D'Agostino K² (normaltest)",
    "stat":      round(float(stat_norm), 4),
    "p_value":   round(float(p_norm), 6),
    "normal":    bool(p_norm > 0.05),
    "verdict":   "Normal (p > 0.05)" if p_norm > 0.05 else "NOT normal (p ≤ 0.05) — use non-parametric tests or bootstrap",
    "n":         int(len(pct)),
}

# ═══════════════════════════════════════════════════════════════════
# 7. t-TEST:  Satisfaction vs Barriers (% values)
# ═══════════════════════════════════════════════════════════════════
sat   = pct_df[pct_df["theme"] == "Satisfaction"]["value"].dropna()
barr  = pct_df[pct_df["theme"] == "Barriers (Non-Buyers)"]["value"].dropna()
t_stat, p_val = sp.ttest_ind(sat, barr, equal_var=False)  # Welch's t-test
# Cohen's d
pooled_sd = math.sqrt((sat.std()**2 + barr.std()**2) / 2)
cohens_d  = (float(sat.mean()) - float(barr.mean())) / pooled_sd if pooled_sd else 0

result["ttest_sat_vs_barriers"] = {
    "group_a": "Satisfaction",
    "group_b": "Barriers (Non-Buyers)",
    "n_a": int(len(sat)), "mean_a": round(float(sat.mean()), 3), "std_a": round(float(sat.std()), 3),
    "n_b": int(len(barr)), "mean_b": round(float(barr.mean()), 3), "std_b": round(float(barr.std()), 3),
    "t_stat":   round(float(t_stat), 4),
    "p_value":  round(float(p_val), 6),
    "cohens_d": round(cohens_d, 4),
    "effect":   "Large" if abs(cohens_d) > 0.8 else "Medium" if abs(cohens_d) > 0.5 else "Small",
    "significant": bool(p_val < 0.05),
    "h0": "Mean % values are the same in Satisfaction vs Barriers themes",
    "h1": "Mean % values differ between Satisfaction and Barriers themes",
    "verdict": f"{'Reject H₀' if p_val < 0.05 else 'Fail to reject H₀'} (p={'<0.001' if p_val<0.001 else round(p_val,4)}). {('Large' if abs(cohens_d)>0.8 else 'Medium' if abs(cohens_d)>0.5 else 'Small')} effect (d={round(cohens_d,3)}).",
}

# ═══════════════════════════════════════════════════════════════════
# 8. PERMUTATION TEST: Purchase Intent buyers vs all others (% rows)
# ═══════════════════════════════════════════════════════════════════
intent_pct = pct_df[pct_df["theme"] == "Purchase Intent"]["value"].dropna().values
other_pct  = pct_df[pct_df["theme"] != "Purchase Intent"]["value"].dropna().values
obs_diff   = float(np.mean(intent_pct) - np.mean(other_pct))

combined = np.concatenate([intent_pct, other_pct])
n_a = len(intent_pct)
n_perm = 10000
perm_diffs = []
for _ in range(n_perm):
    perm = rng.permutation(combined)
    perm_diffs.append(float(np.mean(perm[:n_a]) - np.mean(perm[n_a:])))
p_perm = round(float(np.mean(np.abs(perm_diffs) >= abs(obs_diff))), 4)

result["permutation_test"] = {
    "group_a": "Purchase Intent",
    "group_b": "All other themes",
    "n_a": int(n_a), "mean_a": round(float(np.mean(intent_pct)), 3),
    "n_b": int(len(other_pct)), "mean_b": round(float(np.mean(other_pct)), 3),
    "observed_diff": round(obs_diff, 3),
    "n_permutations": n_perm,
    "p_value": p_perm,
    "significant": bool(p_perm < 0.05),
    "h0": "Purchase Intent % values are drawn from the same distribution as all other themes",
    "verdict": f"{'Significant' if p_perm < 0.05 else 'Not significant'} (p={p_perm}). {'Purchase Intent values differ meaningfully from other themes.' if p_perm<0.05 else 'No strong evidence of a difference.'}",
    # histogram of permutation null distribution
    "hist":  np.histogram(perm_diffs, bins=30)[0].tolist(),
    "edges": [round(e, 3) for e in np.histogram(perm_diffs, bins=30)[1].tolist()],
    "obs_diff": round(obs_diff, 3),
}

# ═══════════════════════════════════════════════════════════════════
# 9. ONE-WAY ANOVA: value across all themes (% rows)
# ═══════════════════════════════════════════════════════════════════
theme_groups = [grp["value"].dropna().values
                for _, grp in pct_df.groupby("theme") if len(grp) >= 2]
f_stat, p_anova = sp.f_oneway(*theme_groups)
# Eta-squared (effect size)
grand_mean = float(pct_df["value"].mean())
ss_between = sum(len(g) * (np.mean(g) - grand_mean)**2 for g in theme_groups)
ss_total   = float(np.sum((pct_df["value"].dropna() - grand_mean)**2))
eta_sq     = round(ss_between / ss_total, 4) if ss_total else 0

result["anova_themes"] = {
    "test":    "One-way ANOVA",
    "f_stat":  round(float(f_stat), 4),
    "p_value": round(float(p_anova), 8),
    "eta_sq":  eta_sq,
    "effect":  "Large" if eta_sq > 0.14 else "Medium" if eta_sq > 0.06 else "Small",
    "n_groups": len(theme_groups),
    "significant": bool(p_anova < 0.05),
    "h0": "Mean % value is the same across all 12 themes",
    "verdict": f"{'Reject H₀' if p_anova < 0.05 else 'Fail to reject H₀'} (F={round(float(f_stat),2)}, p={'<0.001' if p_anova<0.001 else round(p_anova,4)}). η²={eta_sq} ({'Large' if eta_sq>0.14 else 'Medium' if eta_sq>0.06 else 'Small'} effect).",
}

# ═══════════════════════════════════════════════════════════════════
# 10. SAMPLING DEMONSTRATION
# ═══════════════════════════════════════════════════════════════════
pop = pct.values
true_mean = round(float(np.mean(pop)), 3)

def sample_means(pop, n, k=1000):
    return [round(float(np.mean(rng.choice(pop, size=n, replace=True))), 3)
            for _ in range(k)]

sm30  = sample_means(pop, 30)
sm300 = sample_means(pop, 300)

def hist_data(vals, bins=30):
    counts, edges = np.histogram(vals, bins=bins)
    return {"counts": counts.tolist(),
            "edges":  [round(float(e), 3) for e in edges]}

result["sampling"] = {
    "population_mean": true_mean,
    "population_n":    int(len(pop)),
    "n30":  {"n": 30,  "k": 1000, "mean_of_means": round(float(np.mean(sm30)), 3),  "std": round(float(np.std(sm30)), 3),  "hist": hist_data(sm30)},
    "n300": {"n": 300, "k": 1000, "mean_of_means": round(float(np.mean(sm300)), 3), "std": round(float(np.std(sm300)), 3), "hist": hist_data(sm300)},
}

# ═══════════════════════════════════════════════════════════════════
# 11. LINEAR TREND: year vs purchase-intent (buyer %
# ═══════════════════════════════════════════════════════════════════
intent_df = df[
    (df["theme"] == "Purchase Intent") &
    (df["segment"].str.contains("intend to buy", case=False, na=False))
].sort_values("year")
x = intent_df["year"].values.astype(float)
y = intent_df["value"].values.astype(float)
slope, intercept, r_val, p_lr, se_slope = sp.linregress(x, y)
result["linear_trend_intent"] = {
    "slope":     round(float(slope), 4),
    "intercept": round(float(intercept), 2),
    "r":         round(float(r_val), 4),
    "r_sq":      round(float(r_val**2), 4),
    "p_value":   round(float(p_lr), 6),
    "se_slope":  round(float(se_slope), 4),
    "points":    [{"year": int(xi), "value": float(yi),
                   "fitted": round(float(slope * xi + intercept), 2)}
                  for xi, yi in zip(x, y)],
    "verdict": f"Each year, buyer intent increases by ~{round(abs(float(slope)), 1)} pp. R²={round(float(r_val**2), 3)} — year explains {round(float(r_val**2)*100, 1)}% of variance in buyer intent.",
}

# ═══════════════════════════════════════════════════════════════════
# 12. NOT SIGNIFICANT EXAMPLE: year vs barriers (% rows)
# ═══════════════════════════════════════════════════════════════════
barr_df = pct_df[pct_df["theme"] == "Barriers (Non-Buyers)"].groupby("year")["value"].mean()
if len(barr_df) >= 3:
    xb = barr_df.index.values.astype(float)
    yb = barr_df.values.astype(float)
    s_b, i_b, r_b, p_b, _ = sp.linregress(xb, yb)
    result["non_significant_example"] = {
        "description": "Linear trend: year vs mean Barriers (Non-Buyers) %",
        "slope":   round(float(s_b), 4),
        "r":       round(float(r_b), 4),
        "p_value": round(float(p_b), 4),
        "significant": bool(p_b < 0.05),
        "verdict": f"p = {round(float(p_b),3)} — {'significant' if p_b<0.05 else 'NOT significant'}. The year-on-year change in barrier percentages does not follow a consistent linear trend — different barriers move in different directions, so the aggregate mean does not trend predictably.",
        "points": [{"year": int(yr), "value": round(float(v), 2)} for yr, v in zip(xb, yb)],
    }

# ═══════════════════════════════════════════════════════════════════
# 13. PERCENTILE TABLE  (% column, by theme)
# ═══════════════════════════════════════════════════════════════════
pctile_rows = []
for theme, grp in pct_df.groupby("theme"):
    s = grp["value"].dropna()
    if len(s) < 2: continue
    pctile_rows.append({
        "theme": theme, "n": int(len(s)),
        "p10": round(float(s.quantile(0.10)), 1),
        "p25": round(float(s.quantile(0.25)), 1),
        "p50": round(float(s.quantile(0.50)), 1),
        "p75": round(float(s.quantile(0.75)), 1),
        "p90": round(float(s.quantile(0.90)), 1),
    })
result["percentile_table"] = pctile_rows

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(f"Written: {OUT}")
for k, v in result.items():
    if isinstance(v, dict):
        print(f"  {k}: {list(v.keys())[:5]}")
    elif isinstance(v, list):
        print(f"  {k}: {len(v)} items")
