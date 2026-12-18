"""
Generates viz_data.json — all visualisation payloads for the Visualisation section.
Charts: bar (purchase intent by year), stacked bar (channel mix), horizontal bar
(top categories), grouped bar (barriers trend), line+area (trend), heatmap
(theme × year), scatter (value vs base_n), small multiples (sources),
KPI summary.
"""
import pandas as pd, numpy as np, json

CLEAN = r"c:\IBM\Black_Friday_Trends_in_Romania_clean.csv"
OUT   = r"c:\IBM\viz_data.json"

df = pd.read_csv(CLEAN)

viz = {}

# ── KPIs (overall headline numbers) ──────────────────────────────────────
kpis = [
    {"label": "Buyer Intent 2026",   "value": "70%",    "delta": "+13pp since 2023", "up": True},
    {"label": "Actual Purchase 2025","value": "79%",    "delta": "+8pp since 2023",  "up": True},
    {"label": "Avg Budget 2026",     "value": "2,100",  "delta": "RON (+2.6% YoY)",  "up": True},
    {"label": "Planning Horizon",    "value": "4.1 wks","delta": "+0.4w since 2023", "up": True},
    {"label": "BF-Day Tx Mult.",     "value": "1.4×",   "delta": "vs 1.9× in 2023",  "up": False},
    {"label": "Satisfaction Score",  "value": "5.5/7",  "delta": "Stable 2023–2025", "up": None},
]
viz["kpis"] = kpis

# ── CHART 1: Purchase Intent Trend (line + area) ─────────────────────────
intent = df[
    (df["theme"] == "Purchase Intent") &
    (df["metric"].str.contains("intention", case=False, na=False))
].sort_values(["segment","year"])

c1_series = {}
for seg, grp in intent.groupby("segment"):
    c1_series[seg] = [{"year": int(r["year"]), "value": float(r["value"])} for _, r in grp.iterrows()]
viz["chart1_intent_trend"] = {
    "title": "Purchase Intent by Segment (2023–2026)",
    "subtitle": "Buyer intent grew +13pp; undecided shrank from 34% → 24%",
    "series": c1_series,
    "years": [2023, 2024, 2025, 2026],
}

# ── CHART 2: Actual Purchase Rate vs Intent (dual line) ───────────────────
intent_buyers = df[
    (df["theme"] == "Purchase Intent") &
    (df["segment"].str.contains("intend to buy", case=False, na=False))
].sort_values("year")

actual = df[
    (df["theme"] == "Purchase Intent") &
    (df["metric"].str.contains("actual purchase", case=False, na=False))
].sort_values("year")

viz["chart2_intent_vs_actual"] = {
    "title": "Intent to Buy vs Actual Purchase Rate",
    "subtitle": "Conversion gap closed from 14pp (2023) to 17pp (2025)",
    "intent":  [{"year": int(r["year"]), "value": float(r["value"])} for _, r in intent_buyers.iterrows()],
    "actual":  [{"year": int(r["year"]), "value": float(r["value"])} for _, r in actual.iterrows()],
}

# ── CHART 3: Shopping Channel Mix (stacked bar) ───────────────────────────
channels = df[
    (df["theme"] == "Channels") &
    (df["metric"].str.contains("Planned shopping channel", case=False, na=False))
].sort_values(["year","segment"])

seg_order = ["Online", "Hybrid (online and physical)", "Physical only",
             "Have not thought about it yet"]
c3 = {}
for seg in seg_order:
    rows = channels[channels["segment"] == seg].sort_values("year")
    if len(rows):
        c3[seg] = [{"year": int(r["year"]), "value": float(r["value"])} for _, r in rows.iterrows()]
viz["chart3_channels"] = {
    "title": "Shopping Channel Mix by Year",
    "subtitle": "Online rebounded to 60% in 2026 after hybrid wave in 2025",
    "series": c3,
    "years": [2023, 2024, 2025, 2026],
}

# ── CHART 4: Top Product Categories 2026 (horizontal bar, sorted) ────────
cats = df[
    (df["theme"] == "Categories") &
    (df["metric"].str.contains("top 10", case=False, na=False))
].sort_values("value", ascending=False)

viz["chart4_categories"] = {
    "title": "Top Product Categories – Black Friday 2026",
    "subtitle": "Home Appliances & Electronics dominate at 51%; avg buyer targets 3.5 categories",
    "labels": cats["segment"].tolist(),
    "values": [float(v) for v in cats["value"].tolist()],
}

# ── CHART 5: Average Budget Over Time (bar) ───────────────────────────────
budget = df[
    (df["theme"] == "Budget") &
    (df["metric"].str.contains("Average planned", case=False, na=False))
].sort_values("year")

viz["chart5_budget"] = {
    "title": "Average Planned Black Friday Budget (RON)",
    "subtitle": "Budget dipped -6% in 2025 and recovered in 2026",
    "data": [{"year": int(r["year"]), "value": float(r["value"])} for _, r in budget.iterrows()],
}

# ── CHART 6: Barriers Trend (grouped bar) ────────────────────────────────
barriers = df[
    (df["theme"] == "Barriers (Non-Buyers)") &
    (df["metric"].str.contains("Main reason", case=False, na=False)) &
    (~df["segment"].str.contains("new in 2026", case=False, na=False))
].sort_values(["segment","year"])

c6_series = {}
for seg, grp in barriers.groupby("segment"):
    c6_series[seg] = {int(r["year"]): float(r["value"]) for _, r in grp.iterrows()}
viz["chart6_barriers"] = {
    "title": "Main Barriers for Non-Buyers (2023–2026)",
    "subtitle": "Distrust dropped from 44% → 21%; economic caution tripled to 28%",
    "series": c6_series,
    "years": [2023, 2024, 2025, 2026],
}

# ── CHART 7: Information Sources Top 5 (grouped bar) ─────────────────────
info = df[
    (df["theme"] == "Information Sources") &
    (df["metric"].str.contains("learn about BF offers", case=False, na=False))
].sort_values(["segment","year"])

# Top 5 by 2026 value
top5_info = info[info["year"] == info["year"].max()].nlargest(5, "value")["segment"].tolist()
c7_series = {}
for seg in top5_info:
    rows = info[info["segment"] == seg].sort_values("year")
    c7_series[seg] = {int(r["year"]): float(r["value"]) for _, r in rows.iterrows()}
viz["chart7_info_sources"] = {
    "title": "Top 5 Information Sources About BF Offers",
    "subtitle": "Retailer channels (apps/websites) consistently #1; social media stable #2",
    "series": c7_series,
    "years": sorted(info["year"].unique().tolist()),
}

# ── CHART 8: Theme × Year Heatmap ────────────────────────────────────────
piv = df[df["unit"] == "%"].groupby(["theme","year"])["value"].mean().reset_index()
themes = sorted(df["theme"].unique())
years  = sorted(df["year"].unique())
hm_matrix = []
for t in themes:
    row = []
    for y in years:
        sub = piv[(piv["theme"]==t) & (piv["year"]==y)]["value"]
        row.append(round(float(sub.iloc[0]), 1) if len(sub) else None)
    hm_matrix.append(row)
viz["chart8_heatmap"] = {
    "title": "Theme × Year — Mean Survey % Value",
    "subtitle": "Spot which themes shifted most: Channels rose sharply in 2026",
    "themes": themes,
    "years":  [int(y) for y in years],
    "matrix": hm_matrix,
}

# ── CHART 9: Satisfaction Breakdown (stacked bar) ────────────────────────
sat_seg = df[
    (df["theme"] == "Satisfaction") &
    (df["metric"].str.contains("overall BF shopping", case=False, na=False)) &
    (~df["segment"].str.contains("Mean", case=False, na=False))
].sort_values(["year","segment"])

sat_order = [
    "Satisfied (6-7 on 7-point scale)",
    "Neutral (4-5)",
    "Dissatisfied (1-3)"
]
c9 = {}
for seg in sat_order:
    rows = sat_seg[sat_seg["segment"] == seg].sort_values("year")
    if len(rows):
        c9[seg] = [{"year": int(r["year"]), "value": float(r["value"])} for _, r in rows.iterrows()]
viz["chart9_satisfaction"] = {
    "title": "BF Shopping Satisfaction Breakdown",
    "subtitle": "Satisfied share grew from 56% → 59%; dissatisfied consistently <10%",
    "series": c9,
    "years": sorted(sat_seg["year"].unique().tolist()),
}

# ── CHART 10: Discount Expectations + Budget dual axis ────────────────────
disc = df[
    (df["theme"] == "Discount Expectations") &
    (df["metric"].str.contains("Average discount", case=False, na=False))
].sort_values("year")

budg = df[
    (df["theme"] == "Budget") &
    (df["metric"].str.contains("Average planned", case=False, na=False))
].sort_values("year")

viz["chart10_discount_budget"] = {
    "title": "Discount Expected by Undecided Shoppers vs Avg Budget",
    "subtitle": "Undecided need ~50% off to convert; budget and discount threshold are independent",
    "discount": [{"year": int(r["year"]), "value": float(r["value"])} for _, r in disc.iterrows()],
    "budget":   [{"year": int(r["year"]), "value": float(r["value"])} for _, r in budg.iterrows()],
}

# ── CHART 11: Planning Horizon trend (line) ───────────────────────────────
plan = df[
    (df["theme"] == "Planning Horizon") &
    (df["metric"].str.contains("Average weeks", case=False, na=False))
].sort_values("year")

viz["chart11_planning"] = {
    "title": "Average Weeks Planned Ahead for Black Friday",
    "subtitle": "Shoppers plan earlier each year — from 3.7 → 4.1 weeks",
    "data": [{"year": int(r["year"]), "value": float(r["value"])} for _, r in plan.iterrows()],
}

# ── CHART 12: NETOPIA multiplier (bar) ───────────────────────────────────
netopia = df[
    (df["theme"] == "Payments (NETOPIA)") &
    (df["metric"].str.contains("ordinary banking day", case=False, na=False))
].sort_values("year")

viz["chart12_netopia"] = {
    "title": "BF-Day Card Transactions vs Ordinary Day (Multiplier)",
    "subtitle": "BF spike normalising as everyday online payments grow year-round",
    "data": [{"year": int(r["year"]), "value": float(r["value"])} for _, r in netopia.iterrows()],
}

# ── SMALL MULTIPLES: Purchase Intent by source × year ────────────────────
sm_data = []
for src, grp in df[df["theme"]=="Purchase Intent"].groupby("source"):
    by_yr = grp.groupby("year")["value"].mean().reset_index()
    sm_data.append({
        "source": src,
        "data": [{"year": int(r["year"]), "value": round(float(r["value"]),1)} for _, r in by_yr.iterrows()]
    })
viz["small_multiples_intent_source"] = sm_data

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(viz, f, ensure_ascii=False)

print(f"Written: {OUT}")
for k, v in viz.items():
    if isinstance(v, list): print(f"  {k}: {len(v)} items")
    elif isinstance(v, dict): print(f"  {k}: {list(v.keys())[:4]}")
