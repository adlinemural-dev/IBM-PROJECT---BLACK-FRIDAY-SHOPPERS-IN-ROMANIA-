"""
Black Friday Trends in Romania – Full Data Analysis
Reads, cleans, computes statistics, and exports charts as PNG files.
"""

import os
import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")          # non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import warnings
warnings.filterwarnings("ignore")

# ── Paths ──────────────────────────────────────────────────────────────────
CSV_PATH    = r"c:\IBM\Black_Friday_Trends_in_Romania.csv"
OUT_DIR     = r"c:\IBM\charts"
STATS_JSON  = r"c:\IBM\stats.json"
os.makedirs(OUT_DIR, exist_ok=True)

BRAND   = "#1a3c5e"   # dark navy
ACCENT  = "#e8622a"   # orange
GREENS  = ["#1a3c5e", "#2d6a9f", "#5aaccf", "#a8d5ea"]
PALETTE = ["#1a3c5e","#e8622a","#2d9e6b","#c0392b","#8e44ad","#f39c12"]

# ── 1. LOAD ────────────────────────────────────────────────────────────────
df = pd.read_csv(CSV_PATH)
print(f"Loaded  {len(df)} rows × {len(df.columns)} columns")

# ── 2. CLEAN ───────────────────────────────────────────────────────────────
df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
df["theme"]   = df["theme"].str.strip()
df["metric"]  = df["metric"].str.strip()
df["segment"] = df["segment"].str.strip()
df["unit"]    = df["unit"].str.strip()
df["year"]    = df["year"].astype(int)
df["value"]   = pd.to_numeric(df["value"], errors="coerce")
df["base_n"]  = pd.to_numeric(df["base_n"], errors="coerce")

missing_values = df["value"].isna().sum()
missing_base   = df["base_n"].isna().sum()
themes         = sorted(df["theme"].unique().tolist())
years          = sorted(df["year"].unique().tolist())

print(f"Themes  : {themes}")
print(f"Years   : {years}")
print(f"Missing values: {missing_values}  |  missing base_n: {missing_base}")

# ── 3. DESCRIPTIVE STATISTICS ─────────────────────────────────────────────
stats = {}

# 3a. Per-theme summary
theme_stats = (
    df.groupby("theme")["value"]
      .agg(count="count", mean="mean", median="median",
           std="std", min="min", max="max")
      .round(2)
      .reset_index()
)
stats["theme_summary"] = theme_stats.to_dict(orient="records")

# 3b. Year-over-year buyer intent (%)
intent = df[
    (df["theme"] == "Purchase intent") &
    (df["metric"].str.contains("intention", case=False)) &
    (df["segment"].str.contains("Buyers", case=False))
].sort_values("year")
stats["buyer_intent"] = intent[["year","value"]].to_dict(orient="records")

# 3c. Actual purchase rate (conversion)
actual = df[
    (df["theme"] == "Purchase intent") &
    (df["metric"].str.contains("actual purchase", case=False))
].sort_values("year")
stats["actual_purchase"] = actual[["year","value"]].to_dict(orient="records")

# 3d. Average budget (RON)
budget_avg = df[
    (df["theme"] == "Budget") &
    (df["metric"].str.contains("Average planned", case=False))
].sort_values("year")
stats["avg_budget_ron"] = budget_avg[["year","value"]].to_dict(orient="records")

# 3e. Average discount expected by undecided
disc = df[
    (df["theme"] == "Discount expectations") &
    (df["metric"].str.contains("Average discount", case=False))
].sort_values("year")
stats["avg_discount_expected"] = disc[["year","value"]].to_dict(orient="records")

# 3f. Planning weeks
plan = df[
    (df["theme"] == "Planning horizon") &
    (df["metric"].str.contains("Average weeks", case=False))
].sort_values("year")
stats["planning_weeks"] = plan[["year","value"]].to_dict(orient="records")

# 3g. Satisfaction score
sat = df[
    (df["theme"] == "Satisfaction") &
    (df["metric"].str.contains("Mean satisfaction", case=False))
].sort_values("year")
stats["mean_satisfaction"] = sat[["year","value"]].to_dict(orient="records")

# 3h. NETOPIA BF-day multiplier
netopia = df[
    (df["theme"] == "Payments (NETOPIA)") &
    (df["metric"].str.contains("ordinary banking day", case=False))
].sort_values("year")
stats["bf_day_multiplier"] = netopia[["year","value"]].to_dict(orient="records")

# 3i. Channels 2023-2026
channels = df[
    (df["theme"] == "Channels") &
    (df["metric"].str.contains("Planned shopping channel", case=False))
].sort_values(["segment","year"])
stats["channels"] = channels[["year","segment","value"]].to_dict(orient="records")

# 3j. Top categories 2026
cats = df[
    (df["theme"] == "Categories") &
    (df["metric"].str.contains("top 10", case=False))
].sort_values("value", ascending=False)
stats["top_categories_2026"] = cats[["segment","value"]].to_dict(orient="records")

# 3k. Information sources
info_src = df[
    (df["theme"] == "Information sources") &
    (df["metric"].str.contains("learn about BF offers", case=False))
].sort_values(["segment","year"])
stats["info_sources"] = info_src[["year","segment","value"]].to_dict(orient="records")

# 3l. Main barriers (non-buyers) – 4 comparable years
barriers = df[
    (df["theme"] == "Barriers (non-buyers)") &
    (df["metric"].str.contains("Main reason", case=False)) &
    (~df["segment"].str.contains("new in 2026", case=False))
].sort_values(["segment","year"])
stats["barriers"] = barriers[["year","segment","value"]].to_dict(orient="records")

with open(STATS_JSON, "w") as f:
    json.dump(stats, f, indent=2)
print(f"Statistics saved → {STATS_JSON}")

# ── Helper ─────────────────────────────────────────────────────────────────
def save(fig, name):
    p = os.path.join(OUT_DIR, name)
    fig.savefig(p, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"  Chart saved → {p}")

# ── 4. CHARTS ─────────────────────────────────────────────────────────────

# Chart 1 – Purchase intent vs actual purchase rate
fig, ax = plt.subplots(figsize=(8, 4.5))
yrs_i = [r["year"] for r in stats["buyer_intent"]]
val_i = [r["value"] for r in stats["buyer_intent"]]
yrs_a = [r["year"] for r in stats["actual_purchase"]]
val_a = [r["value"] for r in stats["actual_purchase"]]
ax.plot(yrs_i, val_i, marker="o", linewidth=2.5, color=BRAND, label="Intent to buy (%)")
ax.plot(yrs_a, val_a, marker="s", linewidth=2.5, color=ACCENT, linestyle="--", label="Actual purchase (%)")
for x, y in zip(yrs_i, val_i): ax.annotate(f"{y:.0f}%", (x, y), textcoords="offset points", xytext=(0,8), ha="center", fontsize=9, color=BRAND)
for x, y in zip(yrs_a, val_a): ax.annotate(f"{y:.0f}%", (x, y), textcoords="offset points", xytext=(0,-15), ha="center", fontsize=9, color=ACCENT)
ax.set_title("Purchase Intent vs Actual Purchase Rate (2023-2026)", fontsize=13, fontweight="bold", pad=12)
ax.set_ylabel("%")
ax.set_xticks(yrs_i + [y for y in yrs_a if y not in yrs_i])
ax.set_ylim(50, 90)
ax.legend(framealpha=0.4)
ax.grid(axis="y", linestyle="--", alpha=0.4)
ax.spines[["top","right"]].set_visible(False)
save(fig, "01_intent_vs_actual.png")

# Chart 2 – Shopping channel mix (stacked bar)
ch_df = pd.DataFrame(stats["channels"])
ch_pivot = ch_df.pivot_table(index="year", columns="segment", values="value", aggfunc="mean").fillna(0)
seg_order = ["Online","Hybrid (online and physical)","Physical only","Have not thought about it yet"]
seg_order = [s for s in seg_order if s in ch_pivot.columns]
ch_pivot = ch_pivot[seg_order]
colors = ["#1a3c5e","#2d9e6b","#e8622a","#aaaaaa"]
fig, ax = plt.subplots(figsize=(8, 4.5))
bottom = np.zeros(len(ch_pivot))
for i, col in enumerate(ch_pivot.columns):
    ax.bar(ch_pivot.index, ch_pivot[col], bottom=bottom, label=col, color=colors[i % len(colors)], width=0.55)
    for j, (val, bot) in enumerate(zip(ch_pivot[col], bottom)):
        if val >= 5:
            ax.text(ch_pivot.index[j], bot + val/2, f"{val:.0f}%", ha="center", va="center", fontsize=8.5, color="white", fontweight="bold")
    bottom += ch_pivot[col].values
ax.set_title("Shopping Channel Mix by Year (Buyers)", fontsize=13, fontweight="bold", pad=12)
ax.set_ylabel("% of buyers")
ax.set_xticks(ch_pivot.index)
ax.legend(loc="upper right", fontsize=8, framealpha=0.5)
ax.set_ylim(0, 115)
ax.spines[["top","right"]].set_visible(False)
save(fig, "02_channel_mix.png")

# Chart 3 – Top 10 product categories 2026 (horizontal bar)
cat_df = pd.DataFrame(stats["top_categories_2026"]).sort_values("value")
fig, ax = plt.subplots(figsize=(8, 5.5))
bars = ax.barh(cat_df["segment"], cat_df["value"], color=BRAND, height=0.6)
for bar in bars:
    ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
            f"{bar.get_width():.0f}%", va="center", fontsize=9, color=BRAND)
ax.set_title("Top 10 Product Categories – BF 2026 (% of buyers)", fontsize=13, fontweight="bold", pad=12)
ax.set_xlabel("% of buyers")
ax.set_xlim(0, 65)
ax.spines[["top","right"]].set_visible(False)
save(fig, "03_top_categories.png")

# Chart 4 – Average planned budget RON
budget_df = pd.DataFrame(stats["avg_budget_ron"])
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(budget_df["year"], budget_df["value"], color=[ACCENT if y == 2026 else BRAND for y in budget_df["year"]], width=0.5)
for _, row in budget_df.iterrows():
    ax.text(row["year"], row["value"] + 20, f"{row['value']:.0f} RON", ha="center", fontsize=10, fontweight="bold", color="#333")
ax.set_title("Average Planned BF Budget (RON)", fontsize=13, fontweight="bold", pad=12)
ax.set_ylabel("RON")
ax.set_ylim(1800, 2400)
ax.set_xticks(budget_df["year"])
ax.spines[["top","right"]].set_visible(False)
save(fig, "04_avg_budget.png")

# Chart 5 – Discount expectations of undecided
disc_df = pd.DataFrame(stats["avg_discount_expected"])
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(disc_df["year"], disc_df["value"], marker="D", linewidth=2.5, color=ACCENT)
for _, row in disc_df.iterrows():
    ax.annotate(f"{row['value']:.0f}%", (row["year"], row["value"]),
                textcoords="offset points", xytext=(0, 10), ha="center", fontsize=10, fontweight="bold")
ax.set_title("Average Discount Expected by Undecided Shoppers", fontsize=13, fontweight="bold", pad=12)
ax.set_ylabel("% discount")
ax.set_ylim(45, 60)
ax.set_xticks(disc_df["year"])
ax.grid(axis="y", linestyle="--", alpha=0.4)
ax.spines[["top","right"]].set_visible(False)
save(fig, "05_discount_expectations.png")

# Chart 6 – Information sources over time (grouped bar)
src_df = pd.DataFrame(stats["info_sources"])
src_pivot = src_df.pivot_table(index="segment", columns="year", values="value", aggfunc="mean")
src_pivot = src_pivot.sort_values(2026, ascending=False).head(5)
fig, ax = plt.subplots(figsize=(10, 5))
x = np.arange(len(src_pivot))
w = 0.2
yr_cols = sorted(src_pivot.columns)
for i, yr in enumerate(yr_cols):
    ax.bar(x + i*w - (len(yr_cols)-1)*w/2, src_pivot[yr], width=w, label=str(yr), color=GREENS[i % len(GREENS)])
ax.set_title("Top 5 Information Sources About BF Offers (2023-2026)", fontsize=13, fontweight="bold", pad=12)
ax.set_xticks(x)
short_labels = [lbl[:30] + "…" if len(lbl) > 30 else lbl for lbl in src_pivot.index]
ax.set_xticklabels(short_labels, rotation=15, ha="right", fontsize=8.5)
ax.set_ylabel("% of respondents")
ax.legend(title="Year", framealpha=0.4)
ax.spines[["top","right"]].set_visible(False)
save(fig, "06_info_sources.png")

# Chart 7 – Barriers (non-buyers) trend
bar_df = pd.DataFrame(stats["barriers"])
bar_pivot = bar_df.pivot_table(index="segment", columns="year", values="value", aggfunc="mean")
bar_pivot = bar_pivot.dropna(thresh=3)
fig, ax = plt.subplots(figsize=(9, 5))
x = np.arange(len(bar_pivot))
w = 0.2
yr_cols = sorted(bar_pivot.columns)
clrs = ["#1a3c5e","#2d9e6b","#e8622a","#c0392b"]
for i, yr in enumerate(yr_cols):
    ax.bar(x + i*w - (len(yr_cols)-1)*w/2, bar_pivot[yr].fillna(0), width=w, label=str(yr), color=clrs[i % len(clrs)])
ax.set_title("Main Barriers for Non-Buyers (2023-2026)", fontsize=13, fontweight="bold", pad=12)
ax.set_xticks(x)
short_b = [lbl[:28] + "…" if len(lbl) > 28 else lbl for lbl in bar_pivot.index]
ax.set_xticklabels(short_b, rotation=12, ha="right", fontsize=8.5)
ax.set_ylabel("% of non-buyers")
ax.legend(title="Year", framealpha=0.4)
ax.spines[["top","right"]].set_visible(False)
save(fig, "07_barriers.png")

# Chart 8 – Satisfaction breakdown (stacked bar)
sat_seg = df[
    (df["theme"] == "Satisfaction") &
    (df["metric"].str.contains("overall BF shopping", case=False)) &
    (~df["segment"].str.contains("Mean", case=False))
].sort_values(["year","segment"])
sat_pivot = sat_seg.pivot_table(index="year", columns="segment", values="value", aggfunc="mean").fillna(0)
sat_order = [c for c in ["Satisfied (6-7 on 7-point scale)","Neutral (4-5)","Dissatisfied (1-3)"] if c in sat_pivot.columns]
sat_pivot = sat_pivot[sat_order]
sat_colors = ["#2d9e6b","#f0c040","#c0392b"]
fig, ax = plt.subplots(figsize=(7, 4.5))
bottom = np.zeros(len(sat_pivot))
for i, col in enumerate(sat_order):
    ax.bar(sat_pivot.index, sat_pivot[col], bottom=bottom, label=col, color=sat_colors[i], width=0.45)
    for j, (val, bot) in enumerate(zip(sat_pivot[col], bottom)):
        if val >= 4:
            ax.text(sat_pivot.index[j], bot + val/2, f"{val:.0f}%", ha="center", va="center", fontsize=9, color="white", fontweight="bold")
    bottom += sat_pivot[col].values
ax.set_title("BF Shopping Satisfaction Breakdown (2023-2025)", fontsize=13, fontweight="bold", pad=12)
ax.set_ylabel("%")
ax.set_xticks(sat_pivot.index)
ax.set_ylim(0, 115)
ax.legend(loc="upper right", fontsize=8, framealpha=0.5)
ax.spines[["top","right"]].set_visible(False)
save(fig, "08_satisfaction.png")

# Chart 9 – Planning weeks + budget scatter overview
plan_df = pd.DataFrame(stats["planning_weeks"])
budget_df2 = pd.DataFrame(stats["avg_budget_ron"])
merged = pd.merge(plan_df, budget_df2, on="year", suffixes=("_weeks","_budget"))
fig, ax1 = plt.subplots(figsize=(8, 4.5))
ax2 = ax1.twinx()
ax1.bar(merged["year"], merged["value_budget"], color=BRAND, alpha=0.65, width=0.4, label="Avg Budget (RON)")
ax2.plot(merged["year"], merged["value_weeks"], marker="o", color=ACCENT, linewidth=2.5, label="Planning weeks")
for _, r in merged.iterrows():
    ax2.annotate(f"{r['value_weeks']}w", (r["year"], r["value_weeks"]),
                 textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9, color=ACCENT)
ax1.set_title("Planning Horizon vs Average Budget per Year", fontsize=13, fontweight="bold", pad=12)
ax1.set_ylabel("Budget (RON)", color=BRAND)
ax2.set_ylabel("Weeks ahead", color=ACCENT)
ax1.set_xticks(merged["year"])
ax1.set_ylim(1700, 2500)
ax2.set_ylim(3.0, 5.0)
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="lower right", fontsize=8, framealpha=0.4)
ax1.spines[["top"]].set_visible(False)
ax2.spines[["top"]].set_visible(False)
save(fig, "09_planning_budget.png")

# Chart 10 – NETOPIA BF-day payment multiplier
net_df = pd.DataFrame(stats["bf_day_multiplier"])
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(net_df["year"], net_df["value"], color=[ACCENT if y == 2023 else BRAND for y in net_df["year"]], width=0.4)
ax.axhline(1, color="grey", linestyle="--", linewidth=1, label="Ordinary day baseline")
for _, row in net_df.iterrows():
    ax.text(row["year"], row["value"] + 0.03, f"{row['value']}×", ha="center", fontsize=11, fontweight="bold")
ax.set_title("NETOPIA Card Transactions on BF Day vs Ordinary Day", fontsize=13, fontweight="bold", pad=12)
ax.set_ylabel("Multiplier (ordinary day = 1×)")
ax.set_xticks(net_df["year"])
ax.set_ylim(0, 2.5)
ax.legend(framealpha=0.4)
ax.spines[["top","right"]].set_visible(False)
save(fig, "10_netopia_multiplier.png")

# ── 5. PRINT SUMMARY TABLE ────────────────────────────────────────────────
print("\n=== THEME STATISTICS ===")
print(theme_stats.to_string(index=False))

print("\n=== BUYER INTENT TREND ===")
for r in stats["buyer_intent"]: print(f"  {r['year']}: {r['value']}%")

print("\n=== ACTUAL PURCHASE RATE ===")
for r in stats["actual_purchase"]: print(f"  {r['year']}: {r['value']}%")

print("\n=== AVG BUDGET (RON) ===")
for r in stats["avg_budget_ron"]: print(f"  {r['year']}: {r['value']} RON")

print("\n=== DISCOUNT EXPECTED BY UNDECIDED ===")
for r in stats["avg_discount_expected"]: print(f"  {r['year']}: {r['value']}%")

print("\n=== MEAN SATISFACTION SCORE (out of 7) ===")
for r in stats["mean_satisfaction"]: print(f"  {r['year']}: {r['value']}")

print("\nAll done. Charts saved to:", OUT_DIR)
