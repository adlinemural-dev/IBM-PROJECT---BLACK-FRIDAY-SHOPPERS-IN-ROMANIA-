"""
Generates full correlation payload + all distribution data into all_data.json
"""
import pandas as pd, numpy as np, json, math
from scipy import stats as sp_stats

RAW   = r"c:\IBM\Black_Friday_Trends_in_Romania.csv"
CLEAN = r"c:\IBM\Black_Friday_Trends_in_Romania_clean.csv"
LOG   = r"c:\IBM\cleaning_log.json"
PROF  = r"c:\IBM\profile_comparison.json"
OUT   = r"c:\IBM\all_data.json"

raw_df   = pd.read_csv(RAW)
df       = pd.read_csv(CLEAN)

with open(LOG,  encoding="utf-8") as f: log  = json.load(f)
with open(PROF, encoding="utf-8") as f: prof = json.load(f)

NUM_COLS = ["year","value","base_n","slide"]
CAT_COLS = ["theme","metric","segment","unit","source","base_n_missing","value_outlier_flag"]

# ── table rows ────────────────────────────────────────────────────────────
table_rows = df.astype(object).where(df.notna(), None).to_dict(orient="records")

# ── cleaning ──────────────────────────────────────────────────────────────
cleaning_changes = []
for col, d in prof["delta"].items():
    if d["dtype_changed"] or d["null_delta"] != 0:
        cleaning_changes.append({
            "col": col, **d
        })
extra_fixes = [e for e in log if e["rows_affected"] > 0]

# ── distribution ──────────────────────────────────────────────────────────
dist = {}
for col in NUM_COLS:
    s = df[col].dropna().astype(float)
    n_bins = max(5, min(20, int(math.ceil(math.log2(len(s)) + 1))))
    counts, edges = np.histogram(s.values, bins=n_bins)
    q1, q3 = float(s.quantile(0.25)), float(s.quantile(0.75))
    iqr = q3 - q1
    lo, hi = q1 - 1.5*iqr, q3 + 1.5*iqr
    outliers = s[(s < lo) | (s > hi)].tolist()
    dist[col] = {
        "type": "num",
        "hist": {
            "counts": counts.tolist(),
            "edges":  [round(float(e),4) for e in edges],
            "labels": [f"{edges[i]:.1f}–{edges[i+1]:.1f}" for i in range(len(edges)-1)],
        },
        "box": {
            "min": round(float(s.min()),4), "q1": round(q1,4),
            "median": round(float(s.median()),4), "mean": round(float(s.mean()),4),
            "q3": round(q3,4), "max": round(float(s.max()),4),
            "iqr": round(iqr,4), "lo_fence": round(lo,4), "hi_fence": round(hi,4),
            "outliers": [round(o,4) for o in outliers],
            "std": round(float(s.std()),4), "n": int(len(s)),
            "n_null": int(df[col].isna().sum()),
        }
    }

for col in CAT_COLS:
    vc = df[col].astype(str).value_counts()
    total = int(vc.sum())
    top15 = vc.head(15)
    dist[col] = {
        "type": "cat",
        "labels": top15.index.tolist(),
        "counts": top15.values.tolist(),
        "total": total,
        "n_unique": int(df[col].nunique()),
        "n_null": int(df[col].isna().sum()),
    }

# ── CORRELATION ───────────────────────────────────────────────────────────
corr = {}

# 1. Pearson correlation matrix (numeric cols)
pearson = df[NUM_COLS].corr(method="pearson").round(4)
corr["pearson"] = {
    "cols": NUM_COLS,
    "matrix": pearson.values.tolist(),
    "labels": ["year","value","base_n","slide"],
}

# 2. Spearman correlation matrix
spearman = df[NUM_COLS].corr(method="spearman").round(4)
corr["spearman"] = {
    "cols": NUM_COLS,
    "matrix": spearman.values.tolist(),
}

# 3. value by theme (group mean, std, n)
vbt = df.groupby("theme")["value"].agg(
    mean="mean", std="std", count="count", median="median"
).round(2).reset_index()
corr["value_by_theme"] = vbt.to_dict(orient="records")

# 4. value by year (group mean)
vby = df.groupby("year")["value"].agg(
    mean="mean", std="std", count="count"
).round(2).reset_index()
corr["value_by_year"] = vby.to_dict(orient="records")

# 5. value by unit
vbu = df.groupby("unit")["value"].agg(
    mean="mean", std="std", count="count", min="min", max="max"
).round(2).reset_index()
corr["value_by_unit"] = vbu.to_dict(orient="records")

# 6. base_n by source
bbs = df.groupby("source")["base_n"].agg(
    mean="mean", count="count"
).round(1).reset_index()
corr["base_n_by_source"] = bbs.to_dict(orient="records")

# 7. year × theme heatmap (mean value)
pivot = df.groupby(["theme","year"])["value"].mean().reset_index()
themes_sorted = sorted(df["theme"].unique())
years_sorted  = sorted(df["year"].unique())
heatmap_matrix = []
for t in themes_sorted:
    row = []
    for y in years_sorted:
        sub = pivot[(pivot["theme"]==t) & (pivot["year"]==y)]["value"]
        row.append(round(float(sub.iloc[0]),2) if len(sub) else None)
    heatmap_matrix.append(row)
corr["year_theme_heatmap"] = {
    "themes": themes_sorted,
    "years":  [int(y) for y in years_sorted],
    "matrix": heatmap_matrix,
}

# 8. point-biserial: value vs boolean flags
for flag_col in ["base_n_missing","value_outlier_flag"]:
    flag_int = df[flag_col].astype(int)
    r, p = sp_stats.pointbiserialr(flag_int, df["value"].fillna(0))
    corr[f"value_vs_{flag_col}"] = {
        "r": round(float(r),4), "p": round(float(p),4),
        "significant": bool(p < 0.05),
    }

# 9. Cramér's V for categorical pairs (theme×unit, theme×source)
def cramers_v(x, y):
    ct = pd.crosstab(x, y)
    chi2 = sp_stats.chi2_contingency(ct, correction=False)[0]
    n    = ct.sum().sum()
    phi2 = chi2 / n
    r_, k_ = ct.shape
    return round(float(np.sqrt(phi2 / min(r_-1, k_-1))), 4) if min(r_-1,k_-1) > 0 else 0.0

cat_pairs = [
    ("theme","unit"),
    ("theme","source"),
    ("source","unit"),
    ("year","theme"),
    ("year","source"),
]
cramers = []
for c1, c2 in cat_pairs:
    v = cramers_v(df[c1].astype(str), df[c2].astype(str))
    cramers.append({"col1": c1, "col2": c2, "cramers_v": v,
                    "strength": "Strong" if v>0.5 else "Moderate" if v>0.25 else "Weak"})
corr["cramers_v"] = cramers

# 10. value trend: buyers intent over years (key story)
intent_buyers = df[
    (df["theme"]=="Purchase Intent") &
    (df["segment"].str.contains("intend to buy", case=False, na=False))
].sort_values("year")
corr["intent_trend"] = intent_buyers[["year","value"]].to_dict(orient="records")

# 11. scatter data: value vs base_n (for % rows only)
scatter = df[df["unit"]=="%"][["value","base_n","theme","year"]].dropna()
corr["scatter_value_base_n"] = {
    "value":  scatter["value"].round(2).tolist(),
    "base_n": scatter["base_n"].round(0).tolist(),
    "theme":  scatter["theme"].tolist(),
    "year":   scatter["year"].tolist(),
}
r_scatter, p_scatter = sp_stats.pearsonr(scatter["value"], scatter["base_n"])
corr["scatter_value_base_n"]["r"] = round(float(r_scatter),4)
corr["scatter_value_base_n"]["p"] = round(float(p_scatter),4)

# ── meta ──────────────────────────────────────────────────────────────────
meta = {
    "raw_shape":   list(raw_df.shape),
    "clean_shape": list(df.shape),
    "years":       sorted([int(y) for y in df["year"].unique()]),
    "themes":      sorted(df["theme"].unique().tolist()),
    "sources":     sorted(df["source"].unique().tolist()),
    "nulls_total": int(df.isnull().sum().sum()),
    "mem_before":  92721,
    "mem_after":   61161,
}

payload = {
    "meta": meta, "table_rows": table_rows,
    "cleaning_log": log, "cleaning_changes": cleaning_changes, "extra_fixes": extra_fixes,
    "dist": dist, "corr": corr,
    "profile_before": prof["before"], "profile_after": prof["after"],
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False)
print(f"Written {OUT}")
print(f"Corr keys: {list(corr.keys())}")
for k,v in corr.items():
    if isinstance(v,list): print(f"  {k}: {len(v)} items")
    elif isinstance(v,dict): print(f"  {k}: {list(v.keys())[:4]}")
