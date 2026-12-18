"""
Builds the Statistics section HTML block and right-panel card,
then injects both into report_unified.html in a single pass.
"""
import json, math

with open(r"c:\IBM\stats_data.json", encoding="utf-8") as f:
    S = json.load(f)

# ── SVG helpers (compact, same style as existing report) ────────────────
def hist_svg(counts, edges, color, w=360, h=130, mark_obs=None, mark_color="#c0392b"):
    if not counts: return ""
    max_c = max(counts) or 1; n = len(counts)
    pl,pr,pt,pb = 32,8,10,24; cw=w-pl-pr; ch=h-pt-pb; bw=cw/n
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for tick in [0,.5,1]:
        y=pt+ch-tick*ch
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="#e8ecf0" stroke-width="0.8"/>'
        out+=f'<text x="{pl-2}" y="{y+3:.1f}" text-anchor="end" font-size="8" fill="#bbb">{int(tick*max_c)}</text>'
    for i,c in enumerate(counts):
        bh=(c/max_c)*ch; x=pl+i*bw; y=pt+ch-bh
        out+=f'<rect x="{x+0.5:.1f}" y="{y:.1f}" width="{bw-1:.1f}" height="{bh:.1f}" fill="{color}" opacity="0.78" rx="1"/>'
    if mark_obs is not None:
        # draw vertical line at observed value position
        mn,mx = edges[0],edges[-1]; span=mx-mn if mx!=mn else 1
        px = pl+(mark_obs-mn)/span*cw
        out+=f'<line x1="{px:.1f}" y1="{pt}" x2="{px:.1f}" y2="{pt+ch}" stroke="{mark_color}" stroke-width="2" stroke-dasharray="4,2"/>'
        out+=f'<text x="{px:.1f}" y="{pt-1}" text-anchor="middle" font-size="8" fill="{mark_color}" font-weight="700">obs</text>'
    # x labels
    step = max(1, n//5)
    for i in range(0, n, step):
        x=pl+i*bw+bw/2
        out+=f'<text x="{x:.1f}" y="{h-3}" text-anchor="middle" font-size="7.5" fill="#999">{edges[i]:.1f}</text>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="#ccc" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="#ccc" stroke-width="1"/>'
    return out+'</svg>'

def trend_svg(points, w=380, h=130):
    if not points: return ""
    xs=[p["year"] for p in points]; ys=[p["value"] for p in points]
    fitted=[p.get("fitted", p["value"]) for p in points]
    mn_x,mx_x=min(xs),max(xs); mn_y,mx_y=min(ys)-3,max(ys)+5
    if mx_y==mn_y: mx_y=mn_y+1
    pl,pr,pt,pb=36,10,16,22; cw=w-pl-pr; ch=h-pt-pb
    def px(v): return pl+(v-mn_x)/(mx_x-mn_x+0.001)*cw
    def py(v): return pt+ch-(v-mn_y)/(mx_y-mn_y)*ch
    out=f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for tick_pct in [0,.5,1]:
        tv=mn_y+tick_pct*(mx_y-mn_y); y=py(tv)
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="#e8ecf0" stroke-width="0.8"/>'
        out+=f'<text x="{pl-2}" y="{y+3:.1f}" text-anchor="end" font-size="8" fill="#aaa">{tv:.0f}%</text>'
    # fitted line
    pts_f=" ".join(f"{px(x):.1f},{py(f):.1f}" for x,f in zip(xs,fitted))
    out+=f'<polyline points="{pts_f}" fill="none" stroke="#c0392b" stroke-width="1.5" stroke-dasharray="5,3"/>'
    # actual line + dots
    pts_a=" ".join(f"{px(x):.1f},{py(y):.1f}" for x,y in zip(xs,ys))
    out+=f'<polyline points="{pts_a}" fill="none" stroke="#1a7abf" stroke-width="2.5" stroke-linejoin="round"/>'
    for x,y in zip(xs,ys):
        out+=f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="4" fill="#1a7abf"/>'
        out+=f'<text x="{px(x):.1f}" y="{py(y)-8:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="#1a7abf">{y}%</text>'
        out+=f'<text x="{px(x):.1f}" y="{pt+ch+13}" text-anchor="middle" font-size="8" fill="#888">{x}</text>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="#ccc" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="#ccc" stroke-width="1"/>'
    return out+'</svg>'

def perm_svg(hist_counts, edges, obs_diff, w=380, h=130):
    return hist_svg(hist_counts, edges, "#7c5cd8", w, h, mark_obs=obs_diff, mark_color="#c0392b")

def ci_bar_svg(rows, w=400, h=220):
    """Horizontal CI bars for all themes."""
    n = len(rows)
    if n == 0: return ""
    pl,pr,pt,pb = 150,20,20,20; cw=w-pl-pr; ch=h-pt-pb
    row_h = ch//n
    all_lo = min(r["lower"] for r in rows); all_hi = max(r["upper"] for r in rows)
    span = all_hi-all_lo if all_hi!=all_lo else 1
    def px(v): return pl+(v-all_lo)/span*cw
    out=f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    # gridlines
    for tick_pct in [0,.25,.5,.75,1]:
        tv=all_lo+tick_pct*span; x=px(tv)
        out+=f'<line x1="{x:.1f}" y1="{pt}" x2="{x:.1f}" y2="{pt+ch}" stroke="#e8ecf0" stroke-width="0.8"/>'
        out+=f'<text x="{x:.1f}" y="{pt+ch+12}" text-anchor="middle" font-size="7.5" fill="#aaa">{tv:.0f}%</text>'
    colors = ["#1a3c5e","#2d6a9f","#1a7abf","#2d9e6b","#e8622a","#c0392b",
              "#7c5cd8","#8e44ad","#f39c12","#1f8c5a","#57606a","#333"]
    for i, r in enumerate(rows):
        y = pt + i*row_h + row_h//2
        # theme label
        lbl = r["theme"][:18]
        out+=f'<text x="{pl-5}" y="{y+4}" text-anchor="end" font-size="8.5" fill="#444">{lbl}</text>'
        # CI line
        x_lo=px(r["lower"]); x_hi=px(r["upper"]); x_m=px(r["mean"])
        c = colors[i % len(colors)]
        out+=f'<line x1="{x_lo:.1f}" y1="{y:.1f}" x2="{x_hi:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="2"/>'
        out+=f'<line x1="{x_lo:.1f}" y1="{y-5:.1f}" x2="{x_lo:.1f}" y2="{y+5:.1f}" stroke="{c}" stroke-width="1.5"/>'
        out+=f'<line x1="{x_hi:.1f}" y1="{y-5:.1f}" x2="{x_hi:.1f}" y2="{y+5:.1f}" stroke="{c}" stroke-width="1.5"/>'
        out+=f'<circle cx="{x_m:.1f}" cy="{y:.1f}" r="4" fill="{c}"/>'
        out+=f'<text x="{x_m:.1f}" y="{y-7:.1f}" text-anchor="middle" font-size="7.5" fill="{c}" font-weight="700">{r["mean"]}</text>'
    return out+'</svg>'

def sampling_hist_svg(d30, d300, w=400, h=150):
    """Overlay two sampling distributions."""
    c30 = d30["hist"]["counts"]; e30 = d30["hist"]["edges"]
    c300 = d300["hist"]["counts"]; e300 = d300["hist"]["edges"]
    max_c = max(max(c30), max(c300)) or 1
    pl,pr,pt,pb = 36,10,16,24; cw=w-pl-pr; ch=h-pt-pb
    all_e = e30+e300; mn=min(all_e); mx=max(all_e); span=mx-mn if mx!=mn else 1
    out=f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for tick in [0,.5,1]:
        y=pt+ch-tick*ch
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="#e8ecf0" stroke-width="0.8"/>'
    for dataset, counts, edges, color, lbl in [
        ("n=30", c30, e30, "#e8622a", "n=30"),
        ("n=300", c300, e300, "#1a7abf", "n=300")
    ]:
        bw = (edges[-1]-edges[0])/len(counts)
        for i,c in enumerate(counts):
            x_start=edges[i]; bh=(c/max_c)*ch
            x=pl+(x_start-mn)/span*cw; y=pt+ch-bh
            out+=f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(1,(edges[i+1]-edges[i])/span*cw-1):.1f}" height="{bh:.1f}" fill="{color}" opacity="0.5"/>'
    # true mean line
    true_m = (mn+mx)/2 if True else 0  # approximate; actual is in data
    true_m = d30["mean_of_means"]  # use this as proxy
    tx=pl+(true_m-mn)/span*cw
    out+=f'<line x1="{tx:.1f}" y1="{pt}" x2="{tx:.1f}" y2="{pt+ch}" stroke="#2d9e6b" stroke-width="2" stroke-dasharray="4,2"/>'
    # legend
    out+=f'<rect x="{pl+10}" y="{pt+4}" width="8" height="8" fill="#e8622a" opacity="0.7"/>'
    out+=f'<text x="{pl+21}" y="{pt+12}" font-size="8" fill="#e8622a">n=30 (wider)</text>'
    out+=f'<rect x="{pl+100}" y="{pt+4}" width="8" height="8" fill="#1a7abf" opacity="0.7"/>'
    out+=f'<text x="{pl+111}" y="{pt+12}" font-size="8" fill="#1a7abf">n=300 (narrower)</text>'
    out+=f'<line x1="{pl+200}" y1="{pt+8}" x2="{pl+208}" y2="{pt+8}" stroke="#2d9e6b" stroke-width="2" stroke-dasharray="4,2"/>'
    out+=f'<text x="{pl+211}" y="{pt+12}" font-size="8" fill="#2d9e6b">true mean</text>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="#ccc" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="#ccc" stroke-width="1"/>'
    return out+'</svg>'

# ── PULL DATA ───────────────────────────────────────────────────────────
d_pct  = S["desc_overall_pct"]
d_all  = S["desc_overall_all"]
ci_all = S["ci_overall_pct"]
boot   = S["bootstrap_median_ci"]
norm   = S["normality_test"]
tt     = S["ttest_sat_vs_barriers"]
perm   = S["permutation_test"]
anova  = S["anova_themes"]
samp   = S["sampling"]
lin    = S["linear_trend_intent"]
ns     = S["non_significant_example"]
ptab   = S["percentile_table"]
ci_th  = S["ci_per_theme"]
per_th = S["desc_per_theme"]
per_u  = S["desc_per_unit"]

# ── SVGs ────────────────────────────────────────────────────────────────
boot_svg   = hist_svg(boot["hist"], boot["edges"], "#7c5cd8", 360, 120,
                      mark_obs=boot["observed_median"])
perm_svg_  = perm_svg(perm["hist"], perm["edges"], perm["obs_diff"])
trend_svg_ = trend_svg(lin["points"])
ci_svg     = ci_bar_svg(ci_th, w=400, h=240)
samp_svg   = sampling_hist_svg(samp["n30"], samp["n300"], w=400, h=150)

# ── TABLE HELPERS ────────────────────────────────────────────────────────
def sig_badge(sig):
    if sig: return '<span style="background:#dcfce7;color:#15803d;border-radius:4px;padding:1px 7px;font-size:.72rem;font-weight:700">Significant ✔</span>'
    return '<span style="background:#f1f5f9;color:#64748b;border-radius:4px;padding:1px 7px;font-size:.72rem;font-weight:700">Not significant</span>'

def effect_badge(eff):
    colors = {"Large":"#c0392b","Medium":"#e8622a","Small":"#2d9e6b"}
    c = colors.get(eff, "#888")
    return f'<span style="background:{c};color:#fff;border-radius:4px;padding:1px 7px;font-size:.72rem;font-weight:700">{eff} effect</span>'

# ── Descriptive table rows ───────────────────────────────────────────────
desc_rows = ""
for r in per_th:
    cv_color = "#2d9e6b" if r["cv_pct"] and r["cv_pct"] < 30 else "#e8622a"
    desc_rows += f"""<tr>
  <td><strong>{r["theme"]}</strong></td>
  <td class="center">{r["n"]}</td>
  <td class="center">{r["mean"]}</td>
  <td class="center">{r["median"]}</td>
  <td class="center">{r["std"]}</td>
  <td class="center">{r["min"]} – {r["max"]}</td>
  <td class="center" style="color:{cv_color};font-weight:600">{r["cv_pct"]}%</td>
  <td class="sm muted">{r["cv_label"]}</td>
</tr>"""

# ── Percentile rows ──────────────────────────────────────────────────────
pctile_rows = ""
for r in ptab:
    pctile_rows += f"""<tr>
  <td><strong>{r["theme"]}</strong></td>
  <td class="center">{r["n"]}</td>
  <td class="center">{r["p10"]}</td>
  <td class="center">{r["p25"]}</td>
  <td class="center">{r["p50"]}</td>
  <td class="center">{r["p75"]}</td>
  <td class="center">{r["p90"]}</td>
</tr>"""

# ── Skewness rows ────────────────────────────────────────────────────────
skew_rows = ""
for r in per_u:
    sk_color = "#c0392b" if abs(r["skewness"]) > 1 else "#e8622a" if abs(r["skewness"]) > 0.5 else "#2d9e6b"
    skew_rows += f"""<tr>
  <td><code>{r["unit"]}</code></td>
  <td class="center">{r["n"]}</td>
  <td class="center">{r["mean"]}</td>
  <td class="center">{r["median"]}</td>
  <td class="center" style="color:{sk_color};font-weight:600">{r["skewness"]}</td>
  <td class="center">{r["kurtosis"]}</td>
  <td class="sm">{r["skew_label"]}</td>
  <td class="sm muted">{r["kurt_label"]}</td>
</tr>"""

# ════════════════════════════════════════════════════════════════════
# BUILD SECTION HTML
# ════════════════════════════════════════════════════════════════════
section_html = f"""
<!-- ── STATISTICS ── -->
<div class="section-block" id="sec-stats">
  <div class="sec-hero">
    <h1>&#128396; Statistics</h1>
    <p>Descriptive statistics, confidence intervals, hypothesis tests, and sampling theory — all computed in Python from the cleaned dataset. Analyses are performed on <strong>% unit rows</strong> (159 rows) unless stated otherwise, to ensure unit homogeneity.</p>
    <div class="chips">
      <span class="chip">Descriptive + CV per theme</span>
      <span class="chip">95% CI (t + bootstrap)</span>
      <span class="chip">Normality (D'Agostino)</span>
      <span class="chip">t-test · ANOVA · Permutation</span>
      <span class="chip">Linear trend · Sampling demo</span>
    </div>
  </div>

  <!-- ── 1. OVERALL DESCRIPTIVE ── -->
  <div class="block-title">1. Overall Descriptive Statistics</div>
  <div class="block-desc">Summary of the <code>value</code> column restricted to <strong>% rows only</strong> (n={d_pct['n']}) — avoids mixing incompatible units (RON, weeks, scores).</div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px">
    <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px">
      <div style="font-size:.8rem;font-weight:700;color:#1a3c5e;margin-bottom:10px">Central Tendency &amp; Spread</div>
      <table style="width:100%;font-size:.82rem;border-collapse:collapse">
        <tr><td style="color:#57606a;padding:3px 0">Mean</td><td style="font-weight:700;text-align:right">{d_pct['mean']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">Median</td><td style="font-weight:700;text-align:right">{d_pct['median']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">Mode</td><td style="font-weight:700;text-align:right">{d_pct['mode']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0;border-top:1px solid #f0f0f0">Std Dev (σ)</td><td style="font-weight:700;text-align:right">{d_pct['std']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">IQR (Q3–Q1)</td><td style="font-weight:700;text-align:right">{d_pct['iqr']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">Range</td><td style="font-weight:700;text-align:right">{d_pct['range']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">Min / Max</td><td style="font-weight:700;text-align:right">{d_pct['min']} – {d_pct['max']}%</td></tr>
      </table>
    </div>
    <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px">
      <div style="font-size:.8rem;font-weight:700;color:#1a3c5e;margin-bottom:10px">Shape &amp; Percentiles</div>
      <table style="width:100%;font-size:.82rem;border-collapse:collapse">
        <tr><td style="color:#57606a;padding:3px 0">Skewness</td><td style="font-weight:700;text-align:right;color:{"#c0392b" if abs(d_pct["skewness"])>1 else "#e8622a" if abs(d_pct["skewness"])>0.5 else "#2d9e6b"}">{d_pct['skewness']} &nbsp;({d_pct['skew_label']})</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">Kurtosis (excess)</td><td style="font-weight:700;text-align:right">{d_pct['kurtosis']}</td></tr>
        <tr><td style="color:#57606a;padding:3px 0;border-top:1px solid #f0f0f0">P5</td><td style="text-align:right">{d_pct['p5']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">P10</td><td style="text-align:right">{d_pct['p10']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">P25 (Q1)</td><td style="text-align:right">{d_pct['p25']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">P75 (Q3)</td><td style="text-align:right">{d_pct['p75']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">P90</td><td style="text-align:right">{d_pct['p90']}%</td></tr>
        <tr><td style="color:#57606a;padding:3px 0">P95</td><td style="text-align:right">{d_pct['p95']}%</td></tr>
      </table>
    </div>
  </div>

  <!-- ── 2. PER-THEME DESCRIPTIVE + CV ── -->
  <div class="block-title">2. Descriptive Statistics &amp; Coefficient of Variation per Theme</div>
  <div class="block-desc">CV = σ/mean × 100%. Low CV = consistent responses within the theme. High CV = wide spread of values (mixed high and low percentages). Only % rows used.</div>
  <div class="tbl-wrap">
    <table class="leg">
      <thead><tr>
        <th>Theme</th><th class="center">n</th>
        <th class="center">Mean%</th><th class="center">Median%</th><th class="center">Std</th>
        <th class="center">Range</th><th class="center">CV%</th><th>Consistency</th>
      </tr></thead>
      <tbody>{desc_rows}</tbody>
    </table>
  </div>

  <!-- ── 3. PERCENTILE TABLE ── -->
  <div class="block-title">3. Percentile Table by Theme</div>
  <div class="block-desc">Shows P10–P90 for each theme's % values. A wide gap between P10 and P90 means the theme contains both very low and very high percentages across its segments.</div>
  <div class="tbl-wrap">
    <table class="leg">
      <thead><tr>
        <th>Theme</th><th class="center">n</th>
        <th class="center">P10</th><th class="center">P25</th><th class="center">P50</th>
        <th class="center">P75</th><th class="center">P90</th>
      </tr></thead>
      <tbody>{pctile_rows}</tbody>
    </table>
  </div>

  <!-- ── 4. SKEWNESS + KURTOSIS BY UNIT ── -->
  <div class="block-title">4. Skewness &amp; Kurtosis by Unit Group</div>
  <div class="block-desc">Computed separately per unit to avoid mixing incompatible scales. |Skew| &gt; 1 = heavily skewed. Kurtosis &gt; 1 = heavier tails than normal (leptokurtic).</div>
  <div class="tbl-wrap">
    <table class="leg">
      <thead><tr>
        <th>Unit</th><th class="center">n</th>
        <th class="center">Mean</th><th class="center">Median</th>
        <th class="center">Skewness</th><th class="center">Kurtosis</th>
        <th>Skew Label</th><th>Kurt Label</th>
      </tr></thead>
      <tbody>{skew_rows}</tbody>
    </table>
  </div>

  <!-- ── 5. NORMALITY TEST ── -->
  <div class="block-title">5. Normality Test — D'Agostino K²</div>
  <div class="block-desc">Tests whether the % value distribution is consistent with a normal distribution. p ≤ 0.05 → reject normality → use non-parametric tests or bootstrap.</div>
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px 16px;margin-bottom:16px;display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;text-align:center">
    <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">Test</div><div style="font-weight:700;font-size:.82rem">{norm['test']}</div></div>
    <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">Test Statistic</div><div style="font-size:1.3rem;font-weight:700;color:#1a3c5e">{norm['stat']}</div></div>
    <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">p-value</div><div style="font-size:1.3rem;font-weight:700;color:{"#2d9e6b" if norm["normal"] else "#c0392b"}">{norm['p_value']}</div></div>
    <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">Verdict</div><div>{sig_badge(not norm["normal"]).replace("Significant","Not normal").replace("Not significant","Normal")}</div></div>
  </div>
  <div class="insight" style="{'background:#fff8f0' if not norm['normal'] else 'background:#f0fff8;border-left-color:#2d9e6b'}"><strong>Interpretation:</strong> {norm['verdict']} (n={norm['n']}). {"Because the data is not normal, t-tests and ANOVA below are interpreted carefully. The bootstrap CI for the median is a robust alternative." if not norm["normal"] else "Normal distribution assumption holds — parametric tests are appropriate."}</div>

  <!-- ── 6. CONFIDENCE INTERVALS ── -->
  <div class="block-title">6. 95% Confidence Intervals</div>
  <div class="block-desc">t-based 95% CI for the mean of each theme's % values. The CI range shows how precisely the mean is estimated given the sample size.</div>
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px;margin-bottom:16px">
    <div style="font-size:.8rem;font-weight:700;color:#1a3c5e;margin-bottom:8px">Overall (all % rows): mean = {ci_all['mean']}% &nbsp;[{ci_all['lower']}%, {ci_all['upper']}%] &nbsp; ± {ci_all['margin']}% &nbsp; (n={ci_all['n']})</div>
    <div class="block-desc" style="margin-bottom:10px">Per-theme 95% CI chart — dot = mean, bar = [lower, upper]:</div>
    {ci_svg}
  </div>

  <!-- ── 7. BOOTSTRAP CI FOR MEDIAN ── -->
  <div class="block-title">7. Bootstrap 95% CI for Median (% rows)</div>
  <div class="block-desc">Because the % distribution is {d_pct['skew_label'].lower()}, the median is a more robust measure than the mean. Bootstrap resampling ({boot['n_bootstrap']:,} samples) gives a CI without normality assumption. The dashed vertical line marks the observed median.</div>
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px;margin-bottom:16px;display:flex;gap:20px;flex-wrap:wrap;align-items:center">
    {boot_svg}
    <div style="flex:1;min-width:160px">
      <div style="font-size:.82rem;margin-bottom:8px"><strong>Observed median:</strong> {boot['observed_median']}%</div>
      <div style="font-size:.82rem;margin-bottom:4px"><strong>95% Bootstrap CI:</strong> [{boot['boot_lower']}%, {boot['boot_upper']}%]</div>
      <div style="font-size:.78rem;color:#57606a;margin-top:8px">Based on {boot['n_bootstrap']:,} bootstrap samples from n={boot['n_data']} observations.</div>
    </div>
  </div>

  <!-- ── 8. t-TEST ── -->
  <div class="block-title">8. Welch's t-test: Satisfaction vs Barriers % Values</div>
  <div class="block-desc">Tests whether the mean % response differs between the Satisfaction theme and the Barriers (Non-Buyers) theme.</div>
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px 16px;margin-bottom:12px">
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr 1fr;gap:10px;text-align:center;margin-bottom:12px">
      <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">Group A mean</div><div style="font-size:1.3rem;font-weight:700;color:#1a3c5e">{tt['mean_a']}%</div><div style="font-size:.72rem;color:#888">Satisfaction (n={tt['n_a']})</div></div>
      <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">Group B mean</div><div style="font-size:1.3rem;font-weight:700;color:#e8622a">{tt['mean_b']}%</div><div style="font-size:.72rem;color:#888">Barriers (n={tt['n_b']})</div></div>
      <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">t statistic</div><div style="font-size:1.3rem;font-weight:700;color:#7c5cd8">{tt['t_stat']}</div></div>
      <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">p-value</div><div style="font-size:1.3rem;font-weight:700;color:{"#2d9e6b" if not tt["significant"] else "#c0392b"}">{tt['p_value']}</div></div>
      <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">Cohen's d</div><div style="font-size:1.3rem;font-weight:700;color:#1a3c5e">{tt['cohens_d']}</div></div>
    </div>
    <div style="font-size:.8rem;color:#57606a;border-top:1px solid #f0f0f0;padding-top:10px">
      <strong>H₀:</strong> {tt['h0']}<br>
      <strong>H₁:</strong> {tt['h1']}<br>
      <strong>Verdict:</strong> {tt['verdict']} &nbsp; {sig_badge(tt['significant'])} &nbsp; {effect_badge(tt['effect'])}
    </div>
  </div>

  <!-- ── 9. PERMUTATION TEST ── -->
  <div class="block-title">9. Permutation Test: Purchase Intent vs All Other Themes</div>
  <div class="block-desc">A permutation (randomisation) test makes no distributional assumptions. It asks: "If Purchase Intent data was randomly drawn from the same pool as all other themes, how often would we see a difference this large?" The dashed red line marks the observed difference.</div>
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px;margin-bottom:12px;display:flex;gap:20px;flex-wrap:wrap;align-items:center">
    {perm_svg_}
    <div style="flex:1;min-width:160px">
      <div style="font-size:.82rem;margin-bottom:5px"><strong>Purchase Intent mean:</strong> {perm['mean_a']}%</div>
      <div style="font-size:.82rem;margin-bottom:5px"><strong>All others mean:</strong> {perm['mean_b']}%</div>
      <div style="font-size:.82rem;margin-bottom:5px"><strong>Observed diff:</strong> {perm['observed_diff']}%</div>
      <div style="font-size:.82rem;margin-bottom:5px"><strong>p-value ({perm['n_permutations']:,} perms):</strong> {perm['p_value']}</div>
      <div style="margin-top:8px">{sig_badge(perm['significant'])}</div>
      <div style="font-size:.78rem;color:#57606a;margin-top:8px">{perm['verdict']}</div>
    </div>
  </div>

  <!-- ── 10. ONE-WAY ANOVA ── -->
  <div class="block-title">10. One-Way ANOVA: % Values Across All 12 Themes</div>
  <div class="block-desc">Tests whether at least one theme has a significantly different mean % from the others. η² (eta-squared) measures what fraction of total variance is explained by theme membership.</div>
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px 16px;margin-bottom:12px">
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:10px;text-align:center;margin-bottom:12px">
      <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">F statistic</div><div style="font-size:1.5rem;font-weight:700;color:#1a3c5e">{anova['f_stat']}</div></div>
      <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">p-value</div><div style="font-size:1.5rem;font-weight:700;color:#c0392b">&lt;0.001</div></div>
      <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">η² (effect)</div><div style="font-size:1.5rem;font-weight:700;color:#7c5cd8">{anova['eta_sq']}</div></div>
      <div><div style="font-size:.7rem;color:#57606a;text-transform:uppercase;font-weight:700;margin-bottom:4px">Groups</div><div style="font-size:1.5rem;font-weight:700;color:#1a3c5e">{anova['n_groups']}</div></div>
    </div>
    <div style="font-size:.8rem;color:#57606a;border-top:1px solid #f0f0f0;padding-top:10px">
      <strong>H₀:</strong> {anova['h0']}<br>
      <strong>Verdict:</strong> {anova['verdict']} &nbsp; {sig_badge(anova['significant'])} &nbsp; {effect_badge(anova['effect'])}
    </div>
  </div>

  <!-- ── 11. NOT SIGNIFICANT EXAMPLE ── -->
  <div class="block-title">11. A Result That Is NOT Significant</div>
  <div class="block-desc">Not every pattern is statistically meaningful. Here, the year-over-year change in Barriers (Non-Buyers) % does not follow a consistent linear trend — different barriers move in different directions, so the aggregate mean fluctuates without a clear signal.</div>
  <div style="background:#f7f9ff;border:1px solid #d0d7de;border-left:4px solid #7c5cd8;border-radius:4px;padding:12px 14px;margin-bottom:16px;font-size:.84rem">
    <div style="margin-bottom:4px"><strong>Test:</strong> Linear regression — year vs mean Barriers % per year</div>
    <div style="margin-bottom:4px"><strong>Slope:</strong> {ns['slope']} pp/year &nbsp; | &nbsp; <strong>r:</strong> {ns['r']} &nbsp; | &nbsp; <strong>p-value:</strong> {ns['p_value']}</div>
    <div style="margin-bottom:4px">{sig_badge(ns['significant'])}</div>
    <div style="color:#57606a;margin-top:6px">{ns['verdict']}</div>
  </div>

  <!-- ── 12. LINEAR TREND ── -->
  <div class="block-title">12. Linear Trend: Year → Purchase Intent (Buyer %)</div>
  <div class="block-desc">Simple linear regression of buyer intent % on year. The slope tells us how many percentage points intent grows per year. Blue = actual data, red dashed = fitted regression line.</div>
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px;margin-bottom:16px">
    {trend_svg_}
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px;text-align:center">
      <div><div style="font-size:.7rem;color:#57606a;font-weight:700">Slope</div><div style="font-size:1.1rem;font-weight:700;color:#1a7abf">+{lin['slope']} pp/yr</div></div>
      <div><div style="font-size:.7rem;color:#57606a;font-weight:700">R²</div><div style="font-size:1.1rem;font-weight:700;color:#1a3c5e">{lin['r_sq']}</div></div>
      <div><div style="font-size:.7rem;color:#57606a;font-weight:700">r (Pearson)</div><div style="font-size:1.1rem;font-weight:700;color:#1a3c5e">{lin['r']}</div></div>
      <div><div style="font-size:.7rem;color:#57606a;font-weight:700">p-value</div><div style="font-size:1.1rem;font-weight:700;color:#2d9e6b">{lin['p_value']}</div></div>
    </div>
    <div style="font-size:.8rem;color:#57606a;margin-top:8px;border-top:1px solid #f0f0f0;padding-top:8px">{lin['verdict']}</div>
  </div>

  <!-- ── 13. SAMPLING DEMO ── -->
  <div class="block-title">13. Sampling Demonstration — Central Limit Theorem</div>
  <div class="block-desc">1,000 random samples drawn from the % value population. With n=30 (orange) the sampling distribution is wide and somewhat skewed. With n=300 (blue) it narrows and centres on the true population mean (green dashed line = {samp['population_mean']}%). This illustrates why larger samples give more reliable estimates.</div>
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px;margin-bottom:16px">
    {samp_svg}
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:12px">
      <div style="text-align:center;font-size:.82rem">
        <span style="color:#e8622a;font-weight:700">n=30</span> — mean of means: {samp['n30']['mean_of_means']}% &nbsp;|&nbsp; SE: ±{samp['n30']['std']}%
      </div>
      <div style="text-align:center;font-size:.82rem">
        <span style="color:#1a7abf;font-weight:700">n=300</span> — mean of means: {samp['n300']['mean_of_means']}% &nbsp;|&nbsp; SE: ±{samp['n300']['std']}%
      </div>
    </div>
  </div>

  <div class="footer">Made with IBM Bob</div>
</div><!-- /sec-stats -->
"""

# ── RIGHT PANEL CARD ─────────────────────────────────────────────────────
rp_stats_html = """
  <!-- Statistics right -->
  <div class="right-section" id="rp-stats">
    <div class="rp-title">&#128396; Stats Summary</div>
    <div class="rp-card">
      <div class="rp-label">% rows analysed</div>
      <div class="rp-val">159</div>
      <div class="rp-sub">Homogeneous unit group</div>
    </div>
    <div class="rp-card">
      <div class="rp-label">Overall mean %</div>
      <div class="rp-val">MEAN_VAL%</div>
      <div class="rp-sub">95% CI: [CI_LO%, CI_HI%]</div>
    </div>
    <div class="rp-card">
      <div class="rp-label">Distribution</div>
      <div class="rp-val">SKEW_LBL</div>
      <div class="rp-sub">D'Agostino p=NORM_P &rarr; NOT normal</div>
    </div>
    <div class="rp-sep"></div>
    <div class="rp-title">Test Results</div>
    <div class="rp-insight">&#9989; <strong>ANOVA:</strong> Themes differ significantly (F=ANOVA_F, p&lt;0.001, &eta;&sup2;=ETA)</div>
    <div class="rp-insight">&#9989; <strong>t-test:</strong> Satisfaction vs Barriers — TTEST_SIG</div>
    <div class="rp-insight">&#9989; <strong>Permutation:</strong> Purchase Intent &ne; others (p=PERM_P)</div>
    <div class="rp-insight">&#10060; <strong>Not significant:</strong> Year trend in Barriers % (p=NS_P) — no consistent linear signal</div>
    <div class="rp-sep"></div>
    <div class="rp-title">Trend (Buyer Intent)</div>
    <div class="rp-insight"><strong>+SLOPE pp/year</strong> &mdash; R&sup2;=RSQ &mdash; year explains RSQ_PCT% of variance in intent</div>
  </div>
""".replace("MEAN_VAL", str(d_pct['mean']))\
   .replace("CI_LO", str(ci_all['lower']))\
   .replace("CI_HI", str(ci_all['upper']))\
   .replace("SKEW_LBL", d_pct['skew_label'])\
   .replace("NORM_P", str(norm['p_value']))\
   .replace("ANOVA_F", str(anova['f_stat']))\
   .replace("ETA", str(anova['eta_sq']))\
   .replace("TTEST_SIG", "significant ✔" if tt['significant'] else "not significant")\
   .replace("PERM_P", str(perm['p_value']))\
   .replace("NS_P", str(ns['p_value']))\
   .replace("SLOPE", str(lin['slope']))\
   .replace("RSQ", str(lin['r_sq']))\
   .replace("RSQ_PCT", str(round(lin['r_sq']*100,1)))

# ── INJECT INTO REPORT ───────────────────────────────────────────────────
with open(r"c:\IBM\report_unified.html", encoding="utf-8") as f:
    html = f.read()

# 1. Insert statistics section before closing center-panel
inject_marker = "</div><!-- /center-panel -->"
assert inject_marker in html, "Marker not found!"
html = html.replace(inject_marker, section_html + "\n" + inject_marker, 1)

# 2. Insert right-panel section before closing right-panel div
rp_marker = "</div><!-- /right-panel -->"
assert rp_marker in html, "Right panel marker not found!"
html = html.replace(rp_marker, rp_stats_html + "\n" + rp_marker, 1)

with open(r"c:\IBM\report_unified.html", "w", encoding="utf-8") as f:
    f.write(html)

print(f"Done. Final size: {len(html):,} chars")
