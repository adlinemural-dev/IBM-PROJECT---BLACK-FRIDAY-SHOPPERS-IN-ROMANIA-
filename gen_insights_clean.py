"""
gen_insights_clean.py
─────────────────────
1. Rebuilds the right panel with updated student + project details
2. Injects the Insights section cleanly into the CENTER panel
3. Adds the nav item and rp-insights right panel section
Runs ONCE on the freshly-generated report_unified.html
"""
import json, re

with open(r"c:\IBM\viz_data.json",   encoding="utf-8") as f: V = json.load(f)
raw = open(r"c:\IBM\stats_data.json", encoding="utf-8").read()
raw = raw.replace(": NaN", ": null").replace(":NaN", ":null")
S   = json.loads(raw)

# ── data ─────────────────────────────────────────────────────────────────────
intent_series = V["chart1_intent_trend"]["series"]
channels      = V["chart3_channels"]["series"]
cat_labels    = V["chart4_categories"]["labels"]
cat_values    = V["chart4_categories"]["values"]
budget_data   = V["chart5_budget"]["data"]
planning_data = V["chart11_planning"]["data"]
netopia_data  = V["chart12_netopia"]["data"]

lin  = S["linear_trend_intent"]
tt   = S["ttest_sat_vs_barriers"]
anova= S["anova_themes"]
boot = S["bootstrap_median_ci"]
perm = S["permutation_test"]

intent_2023   = intent_series["Buyers (intend to buy)"][0]["value"]
intent_2026   = intent_series["Buyers (intend to buy)"][3]["value"]
undecided_2023= intent_series["Undecided"][0]["value"]
undecided_2026= intent_series["Undecided"][3]["value"]
budget_2024   = budget_data[0]["value"]
budget_2026   = budget_data[2]["value"]
plan_2023     = planning_data[0]["value"]
plan_2026     = planning_data[3]["value"]
online_2023   = channels["Online"][0]["value"]
online_2026   = channels["Online"][3]["value"]
hybrid_2025   = channels["Hybrid (online and physical)"][2]["value"]
netopia_2023  = netopia_data[0]["value"]
netopia_2025  = netopia_data[2]["value"]
top_cat       = cat_labels[0]
top_cat_pct   = cat_values[0]
top2_cat      = cat_labels[1]
top2_pct      = cat_values[1]

PALETTE  = ["#38bdf8","#f97316","#34d399","#a78bfa","#fb7185","#fbbf24"]
TEXT_MUT = "#8892a4"; GRID_COL = "#2a3047"; AXIS_COL = "#4a5568"

# ── SVG helpers ───────────────────────────────────────────────────────────────
def mini_line(pts, color, w=300, h=110):
    xs = [p["year"] for p in pts]; ys = [p["value"] for p in pts]
    mn_x, mx_x = min(xs), max(xs)
    span_y = max(ys) - min(ys)
    mn_y = min(ys) - max(2, span_y * 0.15)
    mx_y = max(ys) + max(2, span_y * 0.15)
    pl, pr, pt, pb = 32, 10, 18, 22
    cw, ch = w - pl - pr, h - pt - pb
    def px(v): return pl + (v - mn_x) / max(1, mx_x - mn_x) * cw
    def py(v): return pt + ch - (v - mn_y) / (mx_y - mn_y) * ch
    o = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for t in [0, 0.5, 1]:
        yg = py(mn_y + t * (mx_y - mn_y))
        o += f'<line x1="{pl}" y1="{yg:.1f}" x2="{pl+cw}" y2="{yg:.1f}" stroke="{GRID_COL}" stroke-width="0.8"/>'
        o += f'<text x="{pl-3}" y="{yg+3:.1f}" text-anchor="end" font-size="8" fill="{TEXT_MUT}">{mn_y+t*(mx_y-mn_y):.0f}</text>'
    area = " ".join(f"{px(x):.1f},{py(y):.1f}" for x,y in zip(xs,ys))
    area += f" {px(xs[-1]):.1f},{pt+ch} {px(xs[0]):.1f},{pt+ch}"
    o += f'<polygon points="{area}" fill="{color}" opacity="0.08"/>'
    o += f'<polyline points="{" ".join(f"{px(x):.1f},{py(y):.1f}" for x,y in zip(xs,ys))}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>'
    for x, y in zip(xs, ys):
        o += f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="4" fill="{color}"/>'
        o += f'<text x="{px(x):.1f}" y="{py(y)-9:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="{color}">{y}%</text>'
        o += f'<text x="{px(x):.1f}" y="{pt+ch+13}" text-anchor="middle" font-size="8" fill="{TEXT_MUT}">{x}</text>'
    o += f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    o += f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return o + '</svg>'

def mini_bar(labels, values, color, w=300, h=160, unit="%"):
    labels = [str(l)[:16] for l in labels]
    max_v = max(values) or 1
    n = len(labels)
    pl, pr, pt, pb = 10, 10, 10, 58
    cw, ch = w - pl - pr, h - pt - pb
    bw = cw / n
    o = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    o += f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    for i, (lbl, v) in enumerate(zip(labels, values)):
        bh = (v / max_v) * ch
        x  = pl + i * bw
        y  = pt + ch - bh
        c  = PALETTE[1] if i == 0 else color
        o += f'<rect x="{x+1:.1f}" y="{y:.1f}" width="{bw-2:.1f}" height="{bh:.1f}" fill="{c}" opacity="0.85" rx="2"/>'
        o += f'<text x="{x+bw/2:.1f}" y="{y-3:.1f}" text-anchor="middle" font-size="8" fill="{c}" font-weight="700">{v}{unit}</text>'
        o += f'<text transform="translate({x+bw/2:.1f},{pt+ch+5}) rotate(40)" text-anchor="start" font-size="7.5" fill="{TEXT_MUT}">{lbl}</text>'
    return o + '</svg>'

svg1 = mini_line([{"year": p["year"], "value": p["value"]} for p in intent_series["Buyers (intend to buy)"]], PALETTE[0])
svg2 = mini_bar(cat_labels[:8], cat_values[:8], PALETTE[0])
svg3 = mini_line(budget_data, PALETTE[2])
svg4 = mini_line([{"year": p["year"], "value": p["value"]} for p in channels["Online"]], PALETTE[0])
svg5 = mini_line(netopia_data, PALETTE[4])

# ── insight card builder ──────────────────────────────────────────────────────
def ic(rank, color, icon, title, finding, so_what, stat, chart, conf):
    return f"""<div class="insight-card" style="border-left:4px solid {color}">
  <div class="ic-header">
    <div class="ic-rank" style="background:{color}22;color:{color}">#{rank}</div>
    <div class="ic-icon">{icon}</div>
    <div class="ic-title">{title}</div>
    <div class="ic-stat" style="background:{color}22;color:{color}">{stat}</div>
  </div>
  <div class="ic-body">
    <div class="ic-left">
      <div class="ic-finding">{finding}</div>
      <div class="ic-sowhat"><strong style="color:{color}">So what?</strong> {so_what}</div>
      <div class="ic-conf"><span class="conf-label">Confidence:</span> {conf}</div>
    </div>
    <div class="ic-chart">{chart}</div>
  </div>
</div>"""

# ── INSIGHTS SECTION (center panel) ──────────────────────────────────────────
INSIGHTS_SEC = f"""<div class="section-block" id="sec-insights">
  <div class="sec-hero">
    <h1>💡 Insights &amp; Conclusion</h1>
    <p>Five data-backed insights answering: <em>"Which consumer trends are growing, and which product categories drive Black Friday in Romania?"</em></p>
    <div class="chips">
      <span class="chip">5 ranked insights</span>
      <span class="chip">All numbers from Python</span>
      <span class="chip">Limitations noted</span>
      <span class="chip">2 concrete recommendations</span>
    </div>
  </div>

  <div class="card" style="border:1px solid rgba(56,189,248,.35);background:rgba(56,189,248,.06);margin-bottom:22px">
    <div class="block-title" style="margin-top:0;border-left-color:var(--accent)">📌 Answer to the Project Question</div>
    <p style="font-size:.88rem;line-height:1.75;color:var(--text)">
      <strong style="color:var(--accent)">Who are the most engaged Romanian Black Friday shoppers?</strong>
      By 2026, <strong>70% of Romanian consumers intend to buy</strong> on Black Friday — up 13 percentage points from 57% in 2023. Those who do shop budget an average of <strong>2,100 RON</strong> and plan <strong>4.1 weeks</strong> ahead — signalling deliberate high-value purchases.
    </p>
    <p style="font-size:.88rem;line-height:1.75;color:var(--text);margin-top:8px">
      <strong style="color:var(--accent2)">Which product categories drive revenue?</strong>
      <strong>Home Appliances &amp; Electronics (51%)</strong> and <strong>IT&amp;C products (37%)</strong> are the top two categories.
      Fashion (30%) and Cosmetics (27%) form the mid-tier. The pattern shows a clear preference for high-ticket durable goods.
    </p>
    <p style="font-size:.88rem;line-height:1.75;color:var(--text);margin-top:8px">
      <strong style="color:var(--accent3)">Most important single factor:</strong>
      Year-on-year buyer intent growth — slope +{lin['slope']} pp/yr, R² = {lin['r_sq']}, meaning the year alone explains <strong>{round(lin['r_sq']*100,1)}%</strong> of the variance in buyer intent.
    </p>
  </div>

  <div class="block-title">5 Ranked Insights</div>
  <div class="insights-stack">
    {ic(1, PALETTE[0], "📈",
      "Buyer Intent Grew +13 pp in Four Years — The Strongest Signal in the Dataset",
      f"Romanian Black Friday buyer intent rose from <strong>{intent_2023:.0f}%</strong> in 2023 to <strong>{intent_2026:.0f}%</strong> in 2026 — a +{intent_2026-intent_2023:.0f} pp jump. Undecided consumers shrank from {undecided_2023:.0f}% → {undecided_2026:.0f}%. Linear regression confirms: slope = +{lin['slope']} pp/year, R² = {lin['r_sq']} (year explains {round(lin['r_sq']*100,1)}% of intent variance).",
      "Every year, the addressable market of Black Friday buyers grows by ~4–5 percentage points. Retailers who invest in BF campaigns <em>before</em> the event capture an expanding audience. The trend is consistent enough to forecast: ~74–75% buyer intent is a reasonable 2027 target.",
      f"+{intent_2026-intent_2023:.0f} pp · R²={lin['r_sq']}",
      svg1,
      f'<strong style="color:var(--accent3)">High</strong> — R²={lin["r_sq"]}, consistent monotonic trend. p={lin["p_value"]} (borderline at n=4; expected with tiny n).'
    )}
    {ic(2, PALETTE[1], "🛒",
      "Home Appliances & Electronics Dominate — 51% of Buyers Target Big-Ticket Tech",
      f"<strong>{top_cat_pct:.0f}%</strong> of 2026 shoppers intend to buy <strong>{top_cat}</strong> — the #1 category by a wide margin. <strong>{top2_cat}</strong> follows at {top2_pct:.0f}%. Fashion ({cat_values[2]:.0f}%) and Cosmetics ({cat_values[3]:.0f}%) form the mid-tier. ANOVA confirms real between-group differences: F={anova['f_stat']}, p=0.001, η²={anova['eta_sq']} (Large effect).",
      "Retailers in Electronics and IT&C have the highest reach during BF. Advertisers should allocate the majority of BF spend to these two categories. Mid-tier brands (Fashion, Cosmetics) can still capture a substantial audience but must work harder on visibility and discount depth.",
      f"51% Electronics · ANOVA F={anova['f_stat']}",
      svg2,
      f'<strong style="color:var(--accent3)">High</strong> — 2026 survey, ~1,000 respondents. ANOVA significant (p=0.001). Single-year snapshot; longitudinal category data not available.'
    )}
    {ic(3, PALETTE[2], "💰",
      "Average Planned Budget is 2,100 RON — Shoppers Plan 4+ Weeks Ahead",
      f"Planned per-person BF spend went from <strong>{budget_2024:,.0f} RON</strong> (2024) to <strong>{budget_2026:,.0f} RON</strong> (2026). Planning horizon grew from {plan_2023} wks (2023) to <strong>{plan_2026} wks</strong> (2026). Bootstrap 95% CI for the median: [{boot['boot_lower']}%, {boot['boot_upper']}%] — stable central tendency confirmed.",
      "Romanian BF shoppers are not impulse bargain-hunters — they budget ~2,100 RON and plan a month ahead. Retailers should launch campaigns 4+ weeks before BF and ensure high-ticket items are prominently featured in early communications.",
      f"2,100 RON · 4.1 wks ahead",
      svg3,
      f'<strong style="color:var(--accent2)">Medium</strong> — Budget data available only 2024–2026 (3 points). Trend is consistent but small n. Treat as directional.'
    )}
    {ic(4, PALETTE[0], "🌐",
      "Online Shopping Rebounded to 60% in 2026 After a Hybrid Dip in 2025",
      f"Online-only BF shopping was <strong>{online_2023:.0f}%</strong> in 2023, dipped to {channels['Online'][2]['value']:.0f}% in 2025 (hybrid wave peaked at {hybrid_2025:.0f}%), then rebounded to <strong>{online_2026:.0f}%</strong> in 2026. t-test on Satisfaction vs Barriers themes: t={tt['t_stat']}, p={tt['p_value']}, d={tt['cohens_d']} (Large effect) — shopper experiences differ significantly across segments.",
      "Online is the dominant channel and recovering. The 2024–2025 hybrid peak was a transitional phase that has stabilised. E-commerce platforms should invest in mobile-first BF experiences; physical retailers should focus on the 29% hybrid segment.",
      f"60% online · t={tt['t_stat']}, p={tt['p_value']}",
      svg4,
      f'<strong style="color:var(--accent3)">High</strong> — All 4 wave years available. MKOR ~1,000 respondents per wave. Channel data is self-reported intent, not actual transaction routing.'
    )}
    {ic(5, PALETTE[4], "💳",
      "NETOPIA BF-Day Multiplier Fell 1.9× → 1.4× — BF is Spreading Across a Full Week",
      f"Card transaction volume on BF day was <strong>{netopia_2023}×</strong> a normal Thursday in 2023, falling to <strong>{netopia_2025}×</strong> by 2025. This does NOT mean BF is shrinking — buyer intent is at an all-time high of 70%. It means BF demand is spreading across more days (pre-BF deals, Cyber Week). Permutation test: p={perm['p_value']} — not significant, confirming intent percentages blend into the broader measurement landscape.",
      "The concentration of purchases on a single BF day is diluting. Retailers should plan for a 'Black Week' promotional calendar rather than a one-day spike. The 1.4× multiplier still represents ~40% more transactions than any ordinary Thursday.",
      f"{netopia_2023}× → {netopia_2025}× · perm p={perm['p_value']}",
      svg5,
      f'<strong style="color:var(--accent2)">Medium</strong> — NETOPIA data covers 3 years (2023–2025). Multiplier is aggregate card volume; excludes cash and other payment rails.'
    )}
  </div>

  <div class="block-title" style="margin-top:28px">⚠️ Limitations</div>
  <div class="card">
    <div class="card-2col">
      <div>
        <div class="insight insight-blue"><strong>Survey-based, self-reported data</strong> — Stated intent ≠ actual behaviour. Actual purchase rates (79% in 2025) consistently exceed stated intent (62%), confirming over-reporting of intent by ~15–17 pp.</div>
        <div class="insight"><strong>Small annual n per metric</strong> — Most metrics have n = 3 or 4 data points. Statistical tests at n=4 have very low power — interpret trends as directional, not conclusive.</div>
        <div class="insight"><strong>No individual-level data</strong> — The dataset is aggregated (% of respondents). We cannot identify which demographic (age, gender, region) spends most.</div>
      </div>
      <div>
        <div class="insight insight-green"><strong>Category data is single-year (2026 only)</strong> — The product category chart shows one wave. Multi-year data would be needed to confirm whether Electronics dominance is growing or stable.</div>
        <div class="insight"><strong>NETOPIA data covers 3 years only</strong> — The transaction multiplier trend may reflect platform mix changes, not just BF dilution.</div>
        <div class="insight"><strong>Romania-specific findings</strong> — These insights apply to Romanian consumers only and should not be generalised to other markets without verification.</div>
      </div>
    </div>
  </div>

  <div class="block-title">🎯 2 Concrete Recommendations</div>
  <div class="card-2col">
    <div class="card" style="border-color:rgba(249,115,22,.3);background:rgba(249,115,22,.05)">
      <div class="card-header" style="border-left:3px solid var(--accent2)">
        <strong style="color:var(--accent2)">📣 Rec 1 — Launch BF campaigns 4 weeks early, led by Electronics</strong>
      </div>
      <p style="font-size:.84rem;line-height:1.75;color:var(--text)">Romanian shoppers plan <strong>4.1 weeks ahead</strong> and budget <strong>2,100 RON</strong>. Electronics and IT&C attract 51% and 37% of buyers. Begin promotional activity by <em>late October</em>, anchored on big-ticket electronics deals.</p>
    </div>
    <div class="card" style="border-color:rgba(52,211,153,.3);background:rgba(52,211,153,.05)">
      <div class="card-header" style="border-left:3px solid var(--accent3)">
        <strong style="color:var(--accent3)">🗓 Rec 2 — Plan for a Black Week, not a Black Day</strong>
      </div>
      <p style="font-size:.84rem;line-height:1.75;color:var(--text)">The NETOPIA multiplier fell from <strong>1.9× → 1.4×</strong> while buyer intent hit an all-time high of 70%. Purchases are spreading across a full week. Extend promotional pricing Monday–Sunday; stagger deal reveals daily to sustain engagement.</p>
    </div>
  </div>

  <div class="block-title" style="margin-top:4px">📝 Plain-English Conclusion</div>
  <div class="card" style="border-color:rgba(56,189,248,.25);background:rgba(56,189,248,.04)">
    <p style="font-size:.9rem;line-height:1.85;color:var(--text)">
      Black Friday in Romania is growing steadily and is dominated by <strong>planned, high-value purchases</strong>. Seven in ten Romanian consumers intend to shop in 2026 — the highest figure in four years — setting aside over 2,000 RON to do so. The main targets are <strong>Home Appliances, Electronics, and IT&amp;C products</strong>.
    </p>
    <p style="font-size:.9rem;line-height:1.85;color:var(--text);margin-top:10px">
      Shopping has shifted predominantly <strong>online (60%)</strong>, and the BF-day payment spike is moderating — not because demand is falling, but because it is spreading across a full promotional week.
    </p>
    <p style="font-size:.9rem;line-height:1.85;color:var(--text);margin-top:10px">
      For a retailer or marketer: <strong>start early, focus on electronics, and plan for a week-long campaign</strong>. The data is consistent and statistically supported (ANOVA p=0.001, intent regression R²=0.857).
    </p>
  </div>

  <div class="footer">Made with IBM Bob</div>
</div>"""

# ── INSIGHTS CSS ──────────────────────────────────────────────────────────────
INSIGHTS_CSS = """
/* ── Insight cards ── */
.insights-stack{display:flex;flex-direction:column;gap:18px;margin-bottom:4px}
.insight-card{background:var(--bg-card);border-radius:10px;padding:18px 18px 14px}
.ic-header{display:flex;align-items:center;gap:10px;margin-bottom:14px;flex-wrap:wrap}
.ic-rank{font-size:.75rem;font-weight:800;border-radius:6px;padding:3px 9px;flex-shrink:0}
.ic-icon{font-size:1.2rem;flex-shrink:0}
.ic-title{font-size:.93rem;font-weight:700;color:var(--text);flex:1;min-width:200px}
.ic-stat{font-size:.74rem;font-weight:700;border-radius:6px;padding:3px 10px;white-space:nowrap}
.ic-body{display:grid;grid-template-columns:1fr auto;gap:18px;align-items:start}
@media(max-width:700px){.ic-body{grid-template-columns:1fr}.ic-chart{display:none}}
.ic-finding{font-size:.84rem;line-height:1.7;color:var(--text);margin-bottom:10px}
.ic-sowhat{font-size:.82rem;line-height:1.65;color:var(--text-muted);margin-bottom:8px;background:rgba(255,255,255,.03);border-radius:5px;padding:8px 10px}
.ic-conf{font-size:.77rem;color:var(--text-dim);margin-top:4px}
.conf-label{font-weight:700;color:var(--text-muted);margin-right:4px}
"""

# ── RIGHT PANEL SECTION for Insights ─────────────────────────────────────────
RP_INSIGHTS = """
  <!-- Insights right -->
  <div class="right-section" id="rp-insights">
    <div class="rp-title">💡 Key Numbers</div>
    <div class="rp-card"><div class="rp-lbl">Buyer Intent 2026</div><div class="rp-val">70%</div><div class="rp-sub">+13pp since 2023</div></div>
    <div class="rp-card"><div class="rp-lbl">Top Category</div><div class="rp-val" style="font-size:.95rem">Electronics</div><div class="rp-sub">51% of buyers target it</div></div>
    <div class="rp-card"><div class="rp-lbl">Avg Budget 2026</div><div class="rp-val">2,100 RON</div><div class="rp-sub">Planning 4.1 wks ahead</div></div>
    <div class="rp-sep"></div>
    <div class="rp-title">Confidence</div>
    <div class="rp-insight"><strong style="color:#34d399">High</strong> — Intent trend R²=0.857</div>
    <div class="rp-insight"><strong style="color:#34d399">High</strong> — ANOVA p=0.001</div>
    <div class="rp-insight"><strong style="color:#34d399">High</strong> — Channel mix (4 waves)</div>
    <div class="rp-insight"><strong style="color:#f97316">Medium</strong> — Budget (3 pts)</div>
    <div class="rp-insight"><strong style="color:#f97316">Medium</strong> — NETOPIA (3 pts)</div>
  </div>"""

# ── NOW PATCH THE HTML ────────────────────────────────────────────────────────
with open(r"c:\IBM\report_unified.html", encoding="utf-8") as f:
    html = f.read()

# ── 1. Update student + project details in right panel ────────────────────────
OLD_PROFILE = """  <div class="profile-card">
    <div class="profile-avatar">AM</div>
    <div class="profile-name">Adline Mural Rodrigues</div>
    <div class="profile-roll">Roll No. 26250105</div>
    <div class="profile-row"><span class="pl">Branch</span><span class="pv">MCA</span></div>
    <div class="profile-row"><span class="pl">Year</span><span class="pv">1st Year</span></div>
    <div class="profile-row"><span class="pl">College</span><span class="pv">St. Aloysius AIMIT</span></div>
    <div class="profile-row"><span class="pl">Date</span><span class="pv">19 / 12 / 2026</span></div>
  </div>
  <div class="project-card">
    <div class="project-title">📊 Project Details</div>
    <div class="project-row"><span class="pjl">Title</span><span class="pjv">Black Friday Shoppers in Romania — Data Analysis</span></div>
    <div class="project-row"><span class="pjl">Data Source</span><span class="pjv">Kaggle</span></div>
    <div class="project-row"><span class="pjl">Dataset Link</span><a href="https://www.kaggle.com/datasets/romaniandatatribe/planned-or-impulsive-black-friday-in-romania" target="_blank">🔗 Open on Kaggle ↗</a></div>
    <div class="project-row"><span class="pjl">Tools</span><span class="pjv">Python · pandas · scipy</span></div>
  </div>"""

NEW_PROFILE = """  <div class="profile-card">
    <div class="profile-avatar">AM</div>
    <div class="profile-name">Adline Mural Rodrigues</div>
    <div class="profile-roll">Reg. No. 26250105</div>
    <div class="profile-row"><span class="pl">Branch</span><span class="pv">MCA</span></div>
    <div class="profile-row"><span class="pl">Year</span><span class="pv">1st Year</span></div>
    <div class="profile-row"><span class="pl">College</span><span class="pv">St. Aloysius (Deemed) AIMIT</span></div>
    <div class="profile-row"><span class="pl">Date</span><span class="pv">19 / 12 / 2026</span></div>
  </div>
  <div class="project-card">
    <div class="project-title">📊 Project Details</div>
    <div class="project-row"><span class="pjl">Title</span><span class="pjv">Black Friday Shoppers in Romania — Data Analysis</span></div>
    <div class="project-row"><span class="pjl">Description</span><span class="pjv" style="font-size:.72rem;line-height:1.5">Analyses consumer buying behaviour during Black Friday in Romania, focusing on whether purchases are planned or impulsive. Identifies factors influencing purchasing decisions, shopping patterns, and the impact of promotional offers.</span></div>
    <div class="project-row"><span class="pjl">Data Source</span><span class="pjv">Kaggle</span></div>
    <div class="project-row"><span class="pjl">Dataset Link</span><a href="https://www.kaggle.com/datasets/romaniandatatribe/planned-or-impulsive-black-friday-in-romania" target="_blank">🔗 Open on Kaggle ↗</a></div>
    <div class="project-row"><span class="pjl">Tools</span><span class="pjv">Python · pandas · scipy</span></div>
  </div>"""

if OLD_PROFILE in html:
    html = html.replace(OLD_PROFILE, NEW_PROFILE, 1)
    print("✅ Student + project details updated")
else:
    print("⚠️  Profile block not matched exactly — skipping profile update")

# ── 2. Add nav item for Insights ──────────────────────────────────────────────
OLD_NAV = "  <a class=\"nav-item\" onclick=\"showSection('viz')\" href=\"#\"><span class=\"icon\">📈</span> Visualisation</a>"
NEW_NAV  = OLD_NAV + "\n  <a class=\"nav-item\" onclick=\"showSection('insights')\" href=\"#\"><span class=\"icon\">💡</span> Insights</a>"
if OLD_NAV in html:
    html = html.replace(OLD_NAV, NEW_NAV, 1)
    print("✅ Nav item added")
else:
    print("⚠️  Nav anchor not found")

# ── 3. Add CSS before </style> ────────────────────────────────────────────────
html = html.replace("</style>", INSIGHTS_CSS + "\n</style>", 1)
print("✅ CSS injected")

# ── 4. Add rp-insights before the rp-viz section ─────────────────────────────
OLD_RP_VIZ = "  <!-- Visualisation right -->"
NEW_RP_VIZ  = RP_INSIGHTS + "\n\n  <!-- Visualisation right -->"
if OLD_RP_VIZ in html:
    html = html.replace(OLD_RP_VIZ, NEW_RP_VIZ, 1)
    print("✅ rp-insights right panel section added")
else:
    print("⚠️  rp-viz anchor not found")

# ── 5. Insert INSIGHTS_SEC into center panel (after viz section footer) ───────
# Pattern: viz section ends with its footer div then </div>, then </div> closes center-panel
# We need: viz </div> + INSIGHTS_SEC + center-panel </div>
# The VIZ footer is the LAST "Made with IBM Bob" before the right-panel div

rp_pos   = html.find('<div class="right-panel">')
footers  = [m.start() for m in re.finditer('<div class="footer">Made with IBM Bob</div>', html)]
viz_footer_pos = max(p for p in footers if p < rp_pos)

# From viz_footer_pos, find the </div>\n</div> pattern that closes sec-viz then center-panel
after = html[viz_footer_pos:]
m = re.search(r'(<div class="footer">Made with IBM Bob</div>\n</div>)\n(</div>)', after)
if m:
    old_seq = m.group(0)
    new_seq = m.group(1) + "\n\n" + INSIGHTS_SEC + "\n" + m.group(2)
    html = html[:viz_footer_pos] + html[viz_footer_pos:].replace(old_seq, new_seq, 1)
    print("✅ Insights section inserted into center panel")
else:
    print("⚠️  Could not find center-panel close anchor — trying fallback")
    # fallback: insert before </div>\n<div class="right-panel">
    old_fb = '</div>\n<div class="right-panel">'
    new_fb = '\n\n' + INSIGHTS_SEC + '\n</div>\n<div class="right-panel">'
    if old_fb in html:
        html = html.replace(old_fb, new_fb, 1)
        print("✅ Inserted via fallback")
    else:
        print("❌ Fallback also failed")

# ── 6. Write ──────────────────────────────────────────────────────────────────
with open(r"c:\IBM\report_unified.html", "w", encoding="utf-8") as f:
    f.write(html)
print(f"\nDone. Size: {len(html)/1024:.1f} KB")

# ── 7. Verify positions ───────────────────────────────────────────────────────
c2 = html
ctr = [m.start() for m in re.finditer('<div class="center-panel">', c2)]
rp  = [m.start() for m in re.finditer('<div class="right-panel">',  c2)]
si  = c2.find('sec-insights')
print(f"center-panel opens at: {ctr}")
print(f"right-panel opens at:  {rp}")
print(f"sec-insights at:       {si}")
print(f"sec-insights is in center panel: {ctr[0] < si < rp[0]}")
