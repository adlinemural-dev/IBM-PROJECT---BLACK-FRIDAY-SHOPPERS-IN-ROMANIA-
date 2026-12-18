"""
Rebuilds report_unified.html from scratch with:
  - Full dark theme
  - All existing sections (About, Cleaning, Distribution, Correlation, Statistics)
  - New Visualisation section (12 charts as inline SVG)
  - Improved colour palette
"""
import json, math, pandas as pd, numpy as np

# ── Load all data payloads ───────────────────────────────────────────────
with open(r"c:\IBM\all_data.json",   encoding="utf-8") as f: P = json.load(f)
with open(r"c:\IBM\stats_data.json", encoding="utf-8") as f: S = json.load(f)
with open(r"c:\IBM\viz_data.json",   encoding="utf-8") as f: V = json.load(f)

meta   = P["meta"];  rows = P["table_rows"]; log = P["cleaning_log"]
fixes  = P["extra_fixes"]; dist = P["dist"]; corr = P["corr"]
prof_b = P["profile_before"]; prof_a = P["profile_after"]

COLS = list(rows[0].keys())
CU="#a78bfa"; CN="#38bdf8"; CC="#34d399"   # purple / cyan / green (dark theme)
COL_DESC = {
    "row_id":"Unique integer identifier for each row (surrogate key).","theme":"High-level topic grouping — 12 themes.",
    "metric":"Exact question label from the MKOR/NETOPIA slide deck (34 unique).","segment":"Sub-group within the metric (83 unique).",
    "year":"Survey wave year: 2023–2026.","value":"Numeric result — varies by unit (%, RON, weeks, score, multiplier, index).",
    "unit":"Unit of measurement (%, RON, weeks, score max 7, x, % change, % of price, hour, index, items).",
    "base_n":"Survey sample size; NaN for NETOPIA payment aggregates.","source":"Data provider (MKOR Survey, MKOR×NETOPIA, NETOPIA).",
    "slide":"Reference slide number in original deck.","note":"Methodological annotation; '—' means no note.",
    "base_n_missing":"Flag: True when base_n is NaN by design.","value_outlier_flag":"Flag: True for IQR-extreme values (kept).",
}
def ct(c):
    if c=="row_id": return "unique"
    if c in {"year","value","base_n","slide"}: return "num"
    return "cat"
def cc(c):
    t=ct(c); return CU if t=="unique" else CN if t=="num" else CC

# ═══════════════════════════════════════════════════════════════════════
# DARK-THEME SVG HELPERS
# ═══════════════════════════════════════════════════════════════════════
BG_CARD  = "#1e2433"
BG_PAGE  = "#141824"
GRID_COL = "#2a3047"
AXIS_COL = "#4a5568"
TEXT_MUT  = "#8892a4"
TEXT_MAIN = "#e2e8f0"

PALETTE = ["#38bdf8","#f97316","#34d399","#a78bfa","#fb7185","#fbbf24","#60a5fa","#e879f9","#2dd4bf","#c084fc","#4ade80","#f43f5e"]

def line_area_svg(series_dict, years, colors, w=520, h=200, show_area=True):
    """Multi-line + area fill chart."""
    all_vals = [v["value"] for s in series_dict.values() for v in s]
    mn_y = max(0, min(all_vals)-5); mx_y = max(all_vals)+5
    pl,pr,pt,pb = 36,14,20,28; cw=w-pl-pr; ch=h-pt-pb
    yr_list = years
    def px(yr): return pl+(yr_list.index(yr))/(max(1,len(yr_list)-1))*cw
    def py(v): return pt+ch-(v-mn_y)/(mx_y-mn_y)*ch
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    # grid
    for tick in [0,.25,.5,.75,1]:
        y=pt+ch-tick*ch; v=mn_y+tick*(mx_y-mn_y)
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="{GRID_COL}" stroke-width="1"/>'
        out+=f'<text x="{pl-3}" y="{y+3:.1f}" text-anchor="end" font-size="9" fill="{TEXT_MUT}">{v:.0f}%</text>'
    for i,yr in enumerate(yr_list):
        x=px(yr)
        out+=f'<line x1="{x:.1f}" y1="{pt}" x2="{x:.1f}" y2="{pt+ch}" stroke="{GRID_COL}" stroke-width="0.8"/>'
        out+=f'<text x="{x:.1f}" y="{pt+ch+14}" text-anchor="middle" font-size="9" fill="{TEXT_MUT}">{yr}</text>'
    for idx,(seg,pts) in enumerate(series_dict.items()):
        c = colors[idx % len(colors)]
        pts_sorted = sorted(pts, key=lambda x: x["year"])
        # area
        if show_area and len(pts_sorted)>1:
            path=f"M{px(pts_sorted[0]['year']):.1f},{py(pts_sorted[0]['value']):.1f} "
            for p in pts_sorted[1:]: path+=f"L{px(p['year']):.1f},{py(p['value']):.1f} "
            path+=f"L{px(pts_sorted[-1]['year']):.1f},{pt+ch} L{px(pts_sorted[0]['year']):.1f},{pt+ch} Z"
            out+=f'<path d="{path}" fill="{c}" opacity="0.08"/>'
        # line
        pts_str=" ".join(f"{px(p['year']):.1f},{py(p['value']):.1f}" for p in pts_sorted)
        out+=f'<polyline points="{pts_str}" fill="none" stroke="{c}" stroke-width="2.2" stroke-linejoin="round"/>'
        for p in pts_sorted:
            out+=f'<circle cx="{px(p["year"]):.1f}" cy="{py(p["value"]):.1f}" r="4" fill="{c}"/>'
            out+=f'<text x="{px(p["year"]):.1f}" y="{py(p["value"])-9:.1f}" text-anchor="middle" font-size="8.5" fill="{c}" font-weight="700">{p["value"]:.0f}%</text>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return out+'</svg>'

def stacked_bar_svg(series_dict, years, colors, w=460, h=220):
    seg_order = list(series_dict.keys())
    n = len(years)
    pl,pr,pt,pb = 36,14,20,50; cw=w-pl-pr; ch=h-pt-pb; bw=cw/(n*1.4)
    # max stack
    max_stack = max(sum(series_dict[s][i]["value"] for s in seg_order if i<len(series_dict[s]))
                    for i in range(n)) or 1
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for tick in [0,.25,.5,.75,1]:
        y=pt+ch-tick*ch; v=tick*100
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="{GRID_COL}" stroke-width="0.8"/>'
        out+=f'<text x="{pl-3}" y="{y+3:.1f}" text-anchor="end" font-size="9" fill="{TEXT_MUT}">{v:.0f}%</text>'
    for i,yr in enumerate(years):
        x_center = pl + (i+0.5)*(cw/n)
        x_bar    = x_center - bw/2
        bottom   = 0.0
        for j,seg in enumerate(seg_order):
            pts = series_dict[seg]
            val_row = next((p for p in pts if p["year"]==yr), None)
            if not val_row: continue
            v = val_row["value"]
            bh = (v/max_stack)*ch
            y  = pt+ch-(bottom+v)/max_stack*ch
            c  = colors[j%len(colors)]
            out+=f'<rect x="{x_bar:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{c}" rx="2"/>'
            if v >= 7:
                out+=f'<text x="{x_bar+bw/2:.1f}" y="{y+bh/2+4:.1f}" text-anchor="middle" font-size="8" fill="#fff" font-weight="600">{v:.0f}%</text>'
            bottom += v
        out+=f'<text x="{x_center:.1f}" y="{pt+ch+13}" text-anchor="middle" font-size="9" fill="{TEXT_MUT}">{yr}</text>'
    # legend
    for j,seg in enumerate(seg_order[:4]):
        lx=pl+j*(cw//4); ly=h-16
        out+=f'<rect x="{lx}" y="{ly}" width="10" height="10" fill="{colors[j%len(colors)]}" rx="2"/>'
        short = seg[:16]+"…" if len(seg)>16 else seg
        out+=f'<text x="{lx+13}" y="{ly+8}" font-size="8" fill="{TEXT_MUT}">{short}</text>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return out+'</svg>'

def hbar_svg(labels, values, color, w=460, h=280, highlight_idx=0):
    n=len(labels); pl,pr,pt,pb=170,50,12,8; cw=w-pl-pr; ch=h-pt-pb
    max_v=max(values) or 1; row_h=ch//n
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for i,(lbl,v) in enumerate(zip(labels,values)):
        y=pt+i*row_h; bh=min(row_h-4,18)
        bw=(v/max_v)*cw
        c = color if i==highlight_idx else f"{color}88"
        out+=f'<text x="{pl-6}" y="{y+bh/2+4:.1f}" text-anchor="end" font-size="9" fill="{TEXT_MAIN if i==highlight_idx else TEXT_MUT}">{lbl[:24]}</text>'
        out+=f'<rect x="{pl}" y="{y+1}" width="{bw:.1f}" height="{bh}" fill="{c}" rx="3"/>'
        out+=f'<text x="{pl+bw+5:.1f}" y="{y+bh/2+4:.1f}" font-size="9" fill="{TEXT_MAIN}">{v:.0f}%</text>'
    return out+'</svg>'

def bar_svg(data, color, w=380, h=180, highlight_yr=2026, unit="%"):
    years_=[d["year"] for d in data]; vals_=[d["value"] for d in data]
    n=len(data); pl,pr,pt,pb=42,14,16,24; cw=w-pl-pr; ch=h-pt-pb; bw=cw/(n*1.4)
    max_v=max(vals_) or 1
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for tick in [0,.5,1]:
        y=pt+ch-tick*ch; v=tick*max_v
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="{GRID_COL}" stroke-width="0.8"/>'
        out+=f'<text x="{pl-3}" y="{y+3:.1f}" text-anchor="end" font-size="9" fill="{TEXT_MUT}">{v:.0f}</text>'
    for i,(yr,v) in enumerate(zip(years_,vals_)):
        x_center=pl+(i+0.5)*(cw/n); x_bar=x_center-bw/2
        bh=(v/max_v)*ch; y=pt+ch-bh
        c = color if yr==highlight_yr else f"{color}66"
        out+=f'<rect x="{x_bar:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{c}" rx="3"/>'
        out+=f'<text x="{x_center:.1f}" y="{y-5:.1f}" text-anchor="middle" font-size="9" fill="{c}" font-weight="700">{v:.0f}{unit}</text>'
        out+=f'<text x="{x_center:.1f}" y="{pt+ch+13}" text-anchor="middle" font-size="9" fill="{TEXT_MUT}">{yr}</text>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return out+'</svg>'

def heatmap_svg(themes, years, matrix, w=500, h=320):
    nr,nc=len(themes),len(years)
    pl,pr,pt,pb=170,14,28,8; cw=(w-pl-pr)//nc; ch=(h-pt-pb)//nr
    all_vals=[v for row in matrix for v in row if v is not None]
    vmin,vmax=min(all_vals),max(all_vals)
    def heat(v):
        if v is None: return "#1e2433"
        t=(v-vmin)/(vmax-vmin) if vmax!=vmin else 0.5
        # dark blue → bright cyan/teal
        r=int(14+t*(56-14)); g=int(24+t*(189-24)); b=int(51+t*(248-51))
        return f"rgb({r},{g},{b})"
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for j,yr in enumerate(years):
        out+=f'<text x="{pl+j*cw+cw//2}" y="18" text-anchor="middle" font-size="10" font-weight="700" fill="{TEXT_MAIN}">{yr}</text>'
    for i,theme in enumerate(themes):
        y=pt+i*ch
        out+=f'<text x="{pl-6}" y="{y+ch//2+4}" text-anchor="end" font-size="8.5" fill="{TEXT_MUT}">{theme[:22]}</text>'
        for j,yr in enumerate(years):
            x=pl+j*cw; v=matrix[i][j]; c=heat(v)
            out+=f'<rect x="{x+1}" y="{y+1}" width="{cw-2}" height="{ch-2}" fill="{c}" rx="2"/>'
            if v is not None:
                tx_col="#fff" if (v-vmin)/(vmax-vmin+0.001)>0.5 else TEXT_MUT
                out+=f'<text x="{x+cw//2}" y="{y+ch//2+4}" text-anchor="middle" font-size="8.5" fill="{tx_col}">{v:.0f}</text>'
    return out+'</svg>'

def dual_line_svg(series_a, series_b, label_a, label_b, col_a, col_b, unit_a="%", unit_b="RON", w=460, h=200):
    all_a=[p["value"] for p in series_a]; all_b=[p["value"] for p in series_b]
    mn_a,mx_a = min(all_a)-3, max(all_a)+5
    mn_b,mx_b = min(all_b)-100, max(all_b)+100
    yrs = sorted(set([p["year"] for p in series_a]+[p["year"] for p in series_b]))
    pl,pr,pt,pb=36,50,20,28; cw=w-pl-pr; ch=h-pt-pb
    def px(yr): return pl+yrs.index(yr)/(max(1,len(yrs)-1))*cw
    def py_a(v): return pt+ch-(v-mn_a)/(mx_a-mn_a)*ch
    def py_b(v): return pt+ch-(v-mn_b)/(mx_b-mn_b)*ch
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for tick in [0,.5,1]:
        y=pt+ch-tick*ch
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="{GRID_COL}" stroke-width="0.8"/>'
        out+=f'<text x="{pl-3}" y="{y+3:.1f}" text-anchor="end" font-size="8" fill="{col_a}">{mn_a+tick*(mx_a-mn_a):.0f}{unit_a}</text>'
        out+=f'<text x="{pl+cw+3}" y="{y+3:.1f}" text-anchor="start" font-size="8" fill="{col_b}">{mn_b+tick*(mx_b-mn_b):.0f}</text>'
    for pts, col, py_fn, lbl in [(series_a,col_a,py_a,label_a),(series_b,col_b,py_b,label_b)]:
        pts_s=sorted(pts,key=lambda x:x["year"])
        pts_str=" ".join(f"{px(p['year']):.1f},{py_fn(p['value']):.1f}" for p in pts_s)
        out+=f'<polyline points="{pts_str}" fill="none" stroke="{col}" stroke-width="2.2" stroke-linejoin="round"/>'
        for p in pts_s:
            out+=f'<circle cx="{px(p["year"]):.1f}" cy="{py_fn(p["value"]):.1f}" r="4" fill="{col}"/>'
    for i,yr in enumerate(yrs):
        out+=f'<text x="{px(yr):.1f}" y="{pt+ch+13}" text-anchor="middle" font-size="9" fill="{TEXT_MUT}">{yr}</text>'
    # legend
    out+=f'<rect x="{pl+10}" y="{pt+4}" width="10" height="4" fill="{col_a}" rx="2"/>'
    out+=f'<text x="{pl+23}" y="{pt+10}" font-size="8" fill="{col_a}">{label_a}</text>'
    out+=f'<rect x="{pl+100}" y="{pt+4}" width="10" height="4" fill="{col_b}" rx="2"/>'
    out+=f'<text x="{pl+113}" y="{pt+10}" font-size="8" fill="{col_b}">{label_b}</text>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return out+'</svg>'

def grouped_bar_svg(series_dict, years, colors, w=500, h=220, max_bars=4):
    segs = list(series_dict.keys())
    n_yr = len(years); n_sg = min(len(segs),max_bars)
    segs = segs[:n_sg]
    pl,pr,pt,pb=36,14,16,52; cw=w-pl-pr; ch=h-pt-pb
    all_vals = [v for s in segs for yr,v in series_dict[s].items()]
    max_v = max(all_vals) if all_vals else 1
    slot_w = cw/n_yr; bw=(slot_w*0.8)/n_sg
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for tick in [0,.5,1]:
        y=pt+ch-tick*ch
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="{GRID_COL}" stroke-width="0.8"/>'
        out+=f'<text x="{pl-3}" y="{y+3:.1f}" text-anchor="end" font-size="9" fill="{TEXT_MUT}">{tick*max_v:.0f}%</text>'
    for i,yr in enumerate(years):
        x_slot=pl+i*slot_w+slot_w*0.1
        out+=f'<text x="{pl+i*slot_w+slot_w/2:.1f}" y="{pt+ch+13}" text-anchor="middle" font-size="9" fill="{TEXT_MUT}">{yr}</text>'
        for j,seg in enumerate(segs):
            v = series_dict[seg].get(yr, 0)
            if not v: continue
            bh=(v/max_v)*ch; y=pt+ch-bh; x=x_slot+j*bw
            c=colors[j%len(colors)]
            out+=f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw-1:.1f}" height="{bh:.1f}" fill="{c}" rx="2"/>'
            if v>=5: out+=f'<text x="{x+bw/2:.1f}" y="{y-3:.1f}" text-anchor="middle" font-size="7.5" fill="{c}">{v:.0f}%</text>'
    # legend
    for j,seg in enumerate(segs):
        lx=pl+j*(cw//n_sg if n_sg else cw); ly=h-20
        out+=f'<rect x="{lx}" y="{ly}" width="10" height="8" fill="{colors[j%len(colors)]}" rx="2"/>'
        short=seg[:17]+"…" if len(seg)>17 else seg
        out+=f'<text x="{lx+13}" y="{ly+7}" font-size="7.5" fill="{TEXT_MUT}">{short}</text>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return out+'</svg>'

def corr_heatmap_svg(labels, matrix, w=320, h=320):
    n=len(labels); pl,pr,pt=50,10,30; cw=(w-pl-pr)//n; ch=(320-pt-10)//n
    def rcolor(r):
        r=max(-1,min(1,r))
        if r>=0: return f"rgb({int(14+r*(14-14))},{int(24+r*(189-24))},{int(51+r*(248-51))})"
        else:
            ar=-r
            return f"rgb({int(14+ar*(248-14))},{int(24+ar*(80-24))},{int(51+ar*(80-51))})"
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for j,lbl in enumerate(labels):
        out+=f'<text x="{pl+j*cw+cw//2}" y="20" text-anchor="middle" font-size="9" font-weight="700" fill="{TEXT_MAIN}">{lbl[:6]}</text>'
    for i,lbl in enumerate(labels):
        y=pt+i*ch+ch//2+4
        out+=f'<text x="{pl-4}" y="{y}" text-anchor="end" font-size="9" fill="{TEXT_MUT}">{lbl[:6]}</text>'
        for j in range(n):
            rv=matrix[i][j]; x=pl+j*cw; yr=pt+i*ch
            out+=f'<rect x="{x+1}" y="{yr+1}" width="{cw-2}" height="{ch-2}" fill="{rcolor(rv)}" rx="2"/>'
            tc=TEXT_MAIN if abs(rv)>0.3 else TEXT_MUT
            out+=f'<text x="{x+cw//2}" y="{yr+ch//2+4}" text-anchor="middle" font-size="9" font-weight="700" fill="{tc}">{rv:.2f}</text>'
    return out+'</svg>'

# ══════════════════════════════════════════════════════════════════════════
# BUILD CHART SVGs
# ══════════════════════════════════════════════════════════════════════════
c1 = line_area_svg(V["chart1_intent_trend"]["series"], V["chart1_intent_trend"]["years"], PALETTE, w=520, h=200)
c2_data = {
    "Intent to Buy":   V["chart2_intent_vs_actual"]["intent"],
    "Actual Purchase": V["chart2_intent_vs_actual"]["actual"],
}
c2 = line_area_svg(c2_data, [2023,2024,2025,2026], [PALETTE[0],PALETTE[1]], w=460, h=180, show_area=True)
c3 = stacked_bar_svg(V["chart3_channels"]["series"], V["chart3_channels"]["years"], PALETTE, w=460, h=220)
c4 = hbar_svg(V["chart4_categories"]["labels"], V["chart4_categories"]["values"], PALETTE[0], w=480, h=300, highlight_idx=0)
c5 = bar_svg(V["chart5_budget"]["data"], PALETTE[2], w=360, h=180, highlight_yr=2026, unit=" RON")
c6 = grouped_bar_svg(V["chart6_barriers"]["series"], V["chart6_barriers"]["years"], PALETTE[3:], w=500, h=220, max_bars=4)
c7 = grouped_bar_svg(V["chart7_info_sources"]["series"], V["chart7_info_sources"]["years"], PALETTE, w=500, h=220, max_bars=5)
c8 = heatmap_svg(V["chart8_heatmap"]["themes"], V["chart8_heatmap"]["years"], V["chart8_heatmap"]["matrix"], w=500, h=320)
c9 = stacked_bar_svg(V["chart9_satisfaction"]["series"], V["chart9_satisfaction"]["years"], ["#34d399","#fbbf24","#f43f5e"], w=380, h=200)
c10 = dual_line_svg(V["chart10_discount_budget"]["discount"], V["chart10_discount_budget"]["budget"], "Discount Expected%", "Avg Budget RON", PALETTE[1], PALETTE[2], unit_a="%", unit_b="RON", w=460, h=200)
c11 = bar_svg(V["chart11_planning"]["data"], PALETTE[5], w=360, h=160, highlight_yr=2026, unit=" wks")
c12 = bar_svg(V["chart12_netopia"]["data"], PALETTE[4], w=360, h=160, highlight_yr=2023, unit="×")
pc = corr_heatmap_svg(corr["pearson"]["labels"], corr["pearson"]["matrix"], w=320, h=320)
sc = corr_heatmap_svg(corr["pearson"]["labels"], corr["spearman"]["matrix"], w=320, h=320)
hm = heatmap_svg(corr["year_theme_heatmap"]["themes"], corr["year_theme_heatmap"]["years"], corr["year_theme_heatmap"]["matrix"], w=500, h=320)

# ══════════════════════════════════════════════════════════════════════════
# BUILD DISTRIBUTION SVGs (histogram + box)
# ══════════════════════════════════════════════════════════════════════════
NUM_COLORS={"year":PALETTE[0],"value":PALETTE[1],"base_n":PALETTE[2],"slide":PALETTE[3]}
CAT_COLORS={"theme":PALETTE[0],"unit":PALETTE[2],"source":PALETTE[3],"metric":PALETTE[0],"segment":PALETTE[6],"base_n_missing":PALETTE[1],"value_outlier_flag":PALETTE[4]}

def hist_svg_dk(hist, color, w=460, h=150):
    counts,edges=hist["counts"],hist["edges"]
    if not counts: return ""
    max_c=max(counts) or 1; n=len(counts); pl,pr,pt,pb=38,10,14,26; cw=w-pl-pr; ch=h-pt-pb; bw=cw/n
    out=f'<svg width="100%" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" style="display:block;max-width:{w}px">'
    for tick in [0,.25,.5,.75,1]:
        y=pt+ch-tick*ch
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="{GRID_COL}" stroke-width="0.7"/>'
        out+=f'<text x="{pl-3}" y="{y+3:.1f}" text-anchor="end" font-size="9" fill="{TEXT_MUT}">{int(tick*max_c)}</text>'
    for i,c in enumerate(counts):
        bh=(c/max_c)*ch; x=pl+i*bw; y=pt+ch-bh
        out+=f'<rect x="{x+0.5:.1f}" y="{y:.1f}" width="{max(0.5,bw-1):.1f}" height="{bh:.1f}" fill="{color}" opacity="0.82" rx="1"/>'
    # x-axis labels: show ~6 evenly spaced
    step=max(1,n//6)
    for i in range(0,n+1,step):
        xe=pl+i*bw
        ev=edges[i] if i<len(edges) else edges[-1]
        out+=f'<text x="{xe:.1f}" y="{h-4}" text-anchor="middle" font-size="8.5" fill="{TEXT_MUT}">{ev:.0f}</text>'
        out+=f'<line x1="{xe:.1f}" y1="{pt+ch}" x2="{xe:.1f}" y2="{pt+ch+3}" stroke="{AXIS_COL}" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1.5"/>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1.5"/>'
    return out+'</svg>'

def box_svg_dk(box, color, w=460, h=80):
    mn,q1,med,q3,mx=box["min"],box["q1"],box["median"],box["q3"],box["max"]
    lo_f,hi_f=box["lo_fence"],box["hi_fence"]; outliers=box["outliers"]
    pl,pr,pt,pb=38,10,16,22; bw2=w-pl-pr; span=mx-mn if mx!=mn else 1
    def px(v): return pl+(v-mn)/span*bw2
    cy=pt+18; bh=20; wlo=max(mn,lo_f); whi=min(mx,hi_f)
    out=f'<svg width="100%" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" style="display:block;max-width:{w}px">'
    # whiskers
    out+=f'<line x1="{px(wlo):.1f}" y1="{cy:.1f}" x2="{px(q1):.1f}" y2="{cy:.1f}" stroke="{color}" stroke-width="1.5"/>'
    out+=f'<line x1="{px(q3):.1f}" y1="{cy:.1f}" x2="{px(whi):.1f}" y2="{cy:.1f}" stroke="{color}" stroke-width="1.5"/>'
    # whisker caps
    for xv in [wlo,whi]:
        out+=f'<line x1="{px(xv):.1f}" y1="{cy-bh/2:.1f}" x2="{px(xv):.1f}" y2="{cy+bh/2:.1f}" stroke="{color}" stroke-width="1.5"/>'
    # IQR box
    box_w=max(2,px(q3)-px(q1))
    out+=f'<rect x="{px(q1):.1f}" y="{cy-bh/2:.1f}" width="{box_w:.1f}" height="{bh}" fill="{color}" opacity="0.22" stroke="{color}" stroke-width="1.5" rx="2"/>'
    # median line
    out+=f'<line x1="{px(med):.1f}" y1="{cy-bh/2:.1f}" x2="{px(med):.1f}" y2="{cy+bh/2:.1f}" stroke="{color}" stroke-width="3"/>'
    # mean diamond
    ms=5; mxp=px(box["mean"])
    out+=f'<polygon points="{mxp:.1f},{cy-ms} {mxp+ms:.1f},{cy} {mxp:.1f},{cy+ms} {mxp-ms:.1f},{cy}" fill="#f97316"/>'
    # outliers
    for ov in outliers:
        out+=f'<circle cx="{px(ov):.1f}" cy="{cy:.1f}" r="3.5" fill="none" stroke="#fb7185" stroke-width="1.5"/>'
    # axis labels
    for val,lbl in [(mn,f"{mn:.0f}"),(q1,f"Q1={q1:.0f}"),(med,f"Md={med:.1f}"),(q3,f"Q3={q3:.0f}"),(mx,f"{mx:.0f}")]:
        out+=f'<text x="{px(val):.1f}" y="{cy+bh/2+13}" text-anchor="middle" font-size="8" fill="{TEXT_MUT}">{lbl}</text>'
    # legend
    out+=f'<rect x="{w-130}" y="2" width="9" height="9" fill="{color}" opacity="0.5"/>'
    out+=f'<text x="{w-118}" y="10" font-size="8" fill="{TEXT_MUT}">IQR box</text>'
    out+=f'<line x1="{w-55}" y1="6" x2="{w-46}" y2="6" stroke="{color}" stroke-width="2"/>'
    out+=f'<text x="{w-44}" y="10" font-size="8" fill="{TEXT_MUT}">med</text>'
    out+=f'<polygon points="{w-14},2 {w-9},6 {w-14},10 {w-19},6" fill="#f97316"/>'
    out+=f'<text x="{w-6}" y="10" font-size="8" fill="{TEXT_MUT}">μ</text>'
    out+=f'<line x1="{pl}" y1="{pt+bh+10}" x2="{pl+bw2}" y2="{pt+bh+10}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return out+'</svg>'

def barchart_dk(labels, counts, color, w=340, h=170, maxb=12):
    labels=[str(l)[:14] for l in labels[:maxb]]; counts=counts[:maxb]
    max_c=max(counts) or 1; n=len(labels)
    pl,pr,pt,pb=8,8,8,54; cw=w-pl-pr; ch=h-pt-pb; bw=cw/n
    out=f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    for i,(lbl,c) in enumerate(zip(labels,counts)):
        bh=(c/max_c)*ch; x=pl+i*bw; y=pt+ch-bh
        out+=f'<rect x="{x+1:.1f}" y="{y:.1f}" width="{bw-2:.1f}" height="{bh:.1f}" fill="{color}" opacity="0.82" rx="2"/>'
        if c>0: out+=f'<text x="{x+bw/2:.1f}" y="{y-2:.1f}" text-anchor="middle" font-size="7.5" fill="{TEXT_MUT}">{c}</text>'
        out+=f'<text transform="translate({x+bw/2:.1f},{pt+ch+4}) rotate(38)" text-anchor="start" font-size="8" fill="{TEXT_MUT}">{lbl}</text>'
    return out+'</svg>'

num_dist_cards=""
for col in ["year","value","base_n","slide"]:
    d=dist[col]; color=NUM_COLORS[col]; box=d["box"]
    sk=(box["mean"]-box["median"])/(box["std"] or 1)
    shape="Right-skewed" if sk>0.5 else "Left-skewed" if sk<-0.5 else "Symmetric"
    n_out=len(box["outliers"]); out_txt=f'{n_out} outlier{"s" if n_out!=1 else ""}' if n_out else "No outliers"
    num_dist_cards+=f'''<div class="card" style="overflow:visible">
  <div class="card-header" style="border-left:3px solid {color}">
    <code style="color:{color}">{col}</code> <span class="badge-type" style="background:{color}22;color:{color}">NUM</span>
  </div>
  <div class="stat-chips">
    <span>n={box["n"]}</span><span>min={box["min"]}</span><span>max={box["max"]}</span>
    <span>μ={box["mean"]}</span><span>med={box["median"]}</span>
    <span>σ={box["std"]}</span><span style="color:#fb7185">{out_txt}</span>
  </div>
  <div style="margin-bottom:6px">
    <div class="chart-label">Histogram — count per bin</div>
    {hist_svg_dk(d["hist"],color)}
  </div>
  <div>
    <div class="chart-label">Box Plot — <em>{shape}</em></div>
    {box_svg_dk(box,color)}
  </div>
</div>'''

cat_dist_cards=""
for col in ["theme","unit","source","metric","segment","base_n_missing","value_outlier_flag"]:
    if col not in dist: continue
    d=dist[col]; color=CAT_COLORS.get(col,PALETTE[0])
    top_val=d["labels"][0] if d["labels"] else "—"
    top_pct=round(d["counts"][0]/d["total"]*100,1) if d["total"] else 0
    cat_dist_cards+=f'''<div class="card">
  <div class="card-header" style="border-left:3px solid {color}">
    <code style="color:{color}">{col}</code> <span class="badge-type" style="background:{color}22;color:{color}">CAT</span>
  </div>
  <div class="stat-chips">
    <span>n={d["total"]}</span><span>{d["n_unique"]} unique</span>
    <span>Top: &ldquo;{str(top_val)[:20]}&rdquo; ({top_pct}%)</span>
  </div>
  <div><div class="chart-label">Value Counts (top {min(12,d["n_unique"])})</div>{barchart_dk(d["labels"],d["counts"],color)}</div>
</div>'''

# ══════════════════════════════════════════════════════════════════════════
# SECTION DATA helpers
# ══════════════════════════════════════════════════════════════════════════
rows_json    = json.dumps(rows, ensure_ascii=False)
col_types_js = json.dumps({c: ct(c) for c in COLS}, ensure_ascii=False)
cols_js      = json.dumps(COLS, ensure_ascii=False)

d_pct  = S["desc_overall_pct"]; ci_all = S["ci_overall_pct"]
boot   = S["bootstrap_median_ci"]; norm = S["normality_test"]
tt     = S["ttest_sat_vs_barriers"]; perm = S["permutation_test"]
anova  = S["anova_themes"]; samp = S["sampling"]
lin    = S["linear_trend_intent"]; ns = S["non_significant_example"]
ptab   = S["percentile_table"]; ci_th = S["ci_per_theme"]
per_th = S["desc_per_theme"]; per_u = S["desc_per_unit"]

mem_saved = round((meta["mem_before"]-meta["mem_after"])/meta["mem_before"]*100,1)
years_str  = ", ".join(str(y) for y in meta["years"])

def sig_b(sig): return f'<span class="{'sig-yes' if sig else 'sig-no'}">{'✔ Significant' if sig else '✗ Not significant'}</span>'
def eff_b(e): c={"Large":"#fb7185","Medium":"#f97316","Small":"#34d399"}.get(e,"#8892a4"); return f'<span style="background:{c}22;color:{c};border-radius:4px;padding:1px 7px;font-size:.72rem;font-weight:700">{e} effect</span>'

desc_rows="".join(f'<tr><td><strong>{r["theme"]}</strong></td><td>{r["n"]}</td><td>{r["mean"]}</td><td>{r["median"]}</td><td>{r["std"]}</td><td>{r["min"]}–{r["max"]}</td><td style="color:{"#34d399" if r["cv_pct"] and r["cv_pct"]<30 else "#f97316"}">{r["cv_pct"]}%</td><td class="muted">{r["cv_label"]}</td></tr>' for r in per_th)
pctile_rows="".join(f'<tr><td><strong>{r["theme"]}</strong></td><td>{r["n"]}</td><td>{r["p10"]}</td><td>{r["p25"]}</td><td>{r["p50"]}</td><td>{r["p75"]}</td><td>{r["p90"]}</td></tr>' for r in ptab)
skew_rows="".join(f'<tr><td><code>{r["unit"]}</code></td><td>{r["n"]}</td><td>{r["mean"]}</td><td>{r["median"]}</td><td style="color:{"#fb7185" if abs(r["skewness"])>1 else "#f97316" if abs(r["skewness"])>0.5 else "#34d399"}">{r["skewness"]}</td><td>{r["kurtosis"]}</td><td>{r["skew_label"]}</td><td class="muted">{r["kurt_label"]}</td></tr>' for r in per_u)

legend_rows="".join(f'<tr><td><code>{col}</code></td><td><span class="badge-type" style="background:{cc(col)}22;color:{cc(col)}">{"Unique ID" if ct(col)=="unique" else "Numerical" if ct(col)=="num" else "Categorical"}</span></td><td><code class="muted">{prof_a["columns"].get(col,{}).get("dtype","")}</code></td><td class="center">{prof_a["columns"].get(col,{}).get("n_unique","—")}</td><td class="center {'text-warn' if prof_a["columns"].get(col,{}).get("nulls",0)>0 else ''}">{prof_a["columns"].get(col,{}).get("nulls",0)}</td><td class="muted sm">{COL_DESC.get(col,"")}</td></tr>' for col in COLS)

check_rows=""
for col in COLS:
    bc=prof_b["columns"].get(col,{}); ac=prof_a["columns"].get(col,{})
    bd,ad=bc.get("dtype","—"),ac.get("dtype","—")
    bn,an=bc.get("nulls",0),ac.get("nulls",0)
    dtype_chg=bd!=ad; null_chg=bn!=an
    ml=[e for e in log if col in e["problem"] or col in e["fix"]]
    action=ml[0]["fix"][:90]+"…" if ml and len(ml[0]["fix"])>90 else (ml[0]["fix"] if ml else "No change needed")
    tags=f'<span class="chip-change chip-blue">dtype: {bd}→{ad}</span>' if dtype_chg else ""
    if null_chg:
        d2=an-bn; s2="+" if d2>0 else ""; c2="chip-green" if d2<0 else "chip-orange"
        tags+=f'<span class="chip-change {c2}">nulls: {bn}→{an} ({s2}{d2})</span>'
    if not tags: tags='<span class="chip-change chip-gray">✔ Clean</span>'
    nb=' <span class="chip-change chip-purple">NEW</span>' if col in ["base_n_missing","value_outlier_flag"] else ""
    check_rows+=f'<tr><td><code>{col}</code>{nb}</td><td><code class="muted">{bd}</code></td><td><code class="{"text-green" if dtype_chg else "muted"}">{ad}</code></td><td class="center {"text-warn" if bn>0 else ""}">{bn}</td><td class="center {"text-warn" if an>0 else ""}">{an}</td><td>{tags}</td><td class="sm muted">{action}</td></tr>'

STEP_NAMES={"1":"Type Coercion","2":"Text Standardisation","3":"Missing Values","4":"Duplicates","5":"Range Checks","6":"Outliers","7":"Dataset-Specific","8":"Memory"}
FIX_ICONS={"1":"🔢","2":"🔤","3":"❓","4":"🔍","5":"📐","6":"📊","7":"⚙️","8":"💾"}
fix_groups={}
for e in fixes: fix_groups.setdefault(e["step"][0],[]).append(e)
fix_cards=""
for g,entries in fix_groups.items():
    fix_cards+=f'<div class="fix-group"><div class="fix-group-title">{FIX_ICONS.get(g,"✦")} Step {g} — {STEP_NAMES.get(g,f"Step {g}")}</div>'
    for e in entries:
        fix_cards+=f'<div class="fix-card"><div class="fix-card-top"><span class="fix-problem">{e["problem"]}</span><span class="fix-badge">{e["rows_affected"]} rows</span></div><div class="fix-action">✔ {e["fix"]}</div><div class="fix-reason">💡 {e["decision_rationale"]}</div></div>'
    fix_cards+="</div>"

cramers=corr["cramers_v"]
cramers_rows="".join(f'<tr><td><code>{c["col1"]}</code></td><td><code>{c["col2"]}</code></td><td class="center" style="color:{"#34d399" if c["cramers_v"]>0.5 else "#f97316"}">{c["cramers_v"]}</td><td><div style="height:8px;width:{int(c["cramers_v"]*160)}px;background:{"#34d399" if c["cramers_v"]>0.5 else "#f97316"};border-radius:3px"></div></td><td><span class="chip-change {"chip-green" if c["cramers_v"]>0.5 else "chip-orange"}">{c["strength"]}</span></td></tr>' for c in cramers)
pb_flag=corr["value_vs_base_n_missing"]; po_flag=corr["value_vs_value_outlier_flag"]
sc_data=corr["scatter_value_base_n"]

kpi_html="".join(f'''<div class="kpi-card">
  <div class="kpi-num">{k["value"]}</div>
  <div class="kpi-lbl">{k["label"]}</div>
  <div class="kpi-delta {'kpi-up' if k["up"]==True else 'kpi-dn' if k["up"]==False else 'kpi-flat'}">{k["delta"]}</div>
</div>''' for k in V["kpis"])

# ══════════════════════════════════════════════════════════════════════════
# BOOTSTRAP + PERMUTATION SVG
# ══════════════════════════════════════════════════════════════════════════
def stats_hist(counts, edges, color, w=330, h=120, mark=None):
    max_c=max(counts) or 1; n=len(counts)
    pl,pr,pt,pb=30,8,10,22; cw=w-pl-pr; ch=h-pt-pb; bw=cw/n
    out=f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for i,c in enumerate(counts):
        bh=(c/max_c)*ch; x=pl+i*bw; y=pt+ch-bh
        out+=f'<rect x="{x+0.5:.1f}" y="{y:.1f}" width="{bw-1:.1f}" height="{bh:.1f}" fill="{color}" opacity="0.78" rx="1"/>'
    if mark is not None:
        mn,mx=edges[0],edges[-1]; span=mx-mn if mx!=mn else 1
        px_m=pl+(mark-mn)/span*cw
        out+=f'<line x1="{px_m:.1f}" y1="{pt}" x2="{px_m:.1f}" y2="{pt+ch}" stroke="#fb7185" stroke-width="2" stroke-dasharray="4,2"/>'
        out+=f'<text x="{px_m:.1f}" y="{pt-1}" text-anchor="middle" font-size="8" fill="#fb7185">obs</text>'
    for i in range(0,n,max(1,n//5)):
        out+=f'<text x="{pl+i*bw+bw/2:.1f}" y="{h-2}" text-anchor="middle" font-size="7.5" fill="{TEXT_MUT}">{edges[i]:.1f}</text>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return out+'</svg>'

def samp_overlay_svg(d30, d300, true_m, w=380, h=140):
    c30=d30["hist"]["counts"]; e30=d30["hist"]["edges"]
    c300=d300["hist"]["counts"]; e300=d300["hist"]["edges"]
    max_c=max(max(c30),max(c300)) or 1
    all_e=e30+e300; mn=min(all_e); mx=max(all_e); span=mx-mn if mx!=mn else 1
    pl,pr,pt,pb=30,8,20,22; cw=w-pl-pr; ch=h-pt-pb
    out=f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for dataset,counts,edges,color in [("n=30",c30,e30,"#f97316"),("n=300",c300,e300,PALETTE[0])]:
        for i,c in enumerate(counts):
            x_start=edges[i]; bh=(c/max_c)*ch
            x=pl+(x_start-mn)/span*cw; y=pt+ch-bh
            bw_px=max(1,(edges[i+1]-edges[i])/span*cw-1)
            out+=f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw_px:.1f}" height="{bh:.1f}" fill="{color}" opacity="0.45"/>'
    tx=pl+(true_m-mn)/span*cw
    out+=f'<line x1="{tx:.1f}" y1="{pt}" x2="{tx:.1f}" y2="{pt+ch}" stroke="#34d399" stroke-width="2" stroke-dasharray="4,2"/>'
    out+=f'<text x="{tx:.1f}" y="{pt-2}" text-anchor="middle" font-size="8" fill="#34d399">true mean</text>'
    out+=f'<rect x="{pl+10}" y="{pt+4}" width="8" height="8" fill="#f97316" opacity="0.6"/>'
    out+=f'<text x="{pl+21}" y="{pt+11}" font-size="8" fill="#f97316">n=30</text>'
    out+=f'<rect x="{pl+70}" y="{pt+4}" width="8" height="8" fill="{PALETTE[0]}" opacity="0.6"/>'
    out+=f'<text x="{pl+81}" y="{pt+11}" font-size="8" fill="{PALETTE[0]}">n=300</text>'
    for i in range(0,len(e30),max(1,len(e30)//5)):
        out+=f'<text x="{pl+(e30[i]-mn)/span*cw:.1f}" y="{h-2}" text-anchor="middle" font-size="7.5" fill="{TEXT_MUT}">{e30[i]:.1f}</text>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return out+'</svg>'

def trend_line_svg(pts,color,w=380,h=130):
    if not pts: return ""
    xs=[p["year"] for p in pts]; ys=[p["value"] for p in pts]
    fitted=[p.get("fitted",p["value"]) for p in pts]
    mn_x,mx_x=min(xs),max(xs); mn_y,mx_y=min(ys)-2,max(ys)+5
    pl,pr,pt,pb=36,10,16,22; cw=w-pl-pr; ch=h-pt-pb
    def px(v): return pl+(v-mn_x)/(mx_x-mn_x+0.001)*cw
    def py(v): return pt+ch-(v-mn_y)/(mx_y-mn_y)*ch
    out=f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for tick in [0,.5,1]:
        y=py(mn_y+tick*(mx_y-mn_y))
        out+=f'<line x1="{pl}" y1="{y:.1f}" x2="{pl+cw}" y2="{y:.1f}" stroke="{GRID_COL}" stroke-width="0.8"/>'
        out+=f'<text x="{pl-2}" y="{y+3:.1f}" text-anchor="end" font-size="8" fill="{TEXT_MUT}">{mn_y+tick*(mx_y-mn_y):.0f}%</text>'
    pf=" ".join(f"{px(x):.1f},{py(f):.1f}" for x,f in zip(xs,fitted))
    out+=f'<polyline points="{pf}" fill="none" stroke="#fb7185" stroke-width="1.5" stroke-dasharray="5,3"/>'
    pa=" ".join(f"{px(x):.1f},{py(y):.1f}" for x,y in zip(xs,ys))
    out+=f'<polyline points="{pa}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>'
    for x,y in zip(xs,ys):
        out+=f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="4" fill="{color}"/>'
        out+=f'<text x="{px(x):.1f}" y="{py(y)-9:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="{color}">{y}%</text>'
        out+=f'<text x="{px(x):.1f}" y="{pt+ch+13}" text-anchor="middle" font-size="8" fill="{TEXT_MUT}">{x}</text>'
    out+=f'<line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    out+=f'<line x1="{pl}" y1="{pt+ch}" x2="{pl+cw}" y2="{pt+ch}" stroke="{AXIS_COL}" stroke-width="1"/>'
    return out+'</svg>'

def ci_bars_svg(rows, w=400, h=240):
    n=len(rows)
    if n==0: return ""
    pl,pr,pt,pb=155,20,20,20; cw=w-pl-pr; ch=h-pt-pb; row_h=ch//n
    all_lo=min(r["lower"] for r in rows); all_hi=max(r["upper"] for r in rows)
    span=all_hi-all_lo if all_hi!=all_lo else 1
    def px(v): return pl+(v-all_lo)/span*cw
    out=f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    for tick in [0,.25,.5,.75,1]:
        tv=all_lo+tick*span; x=px(tv)
        out+=f'<line x1="{x:.1f}" y1="{pt}" x2="{x:.1f}" y2="{pt+ch}" stroke="{GRID_COL}" stroke-width="0.8"/>'
        out+=f'<text x="{x:.1f}" y="{pt+ch+12}" text-anchor="middle" font-size="7.5" fill="{TEXT_MUT}">{tv:.0f}%</text>'
    for i,r in enumerate(rows):
        y=pt+i*row_h+row_h//2; c=PALETTE[i%len(PALETTE)]
        out+=f'<text x="{pl-5}" y="{y+4}" text-anchor="end" font-size="8.5" fill="{TEXT_MUT}">{r["theme"][:18]}</text>'
        x_lo=px(r["lower"]); x_hi=px(r["upper"]); x_m=px(r["mean"])
        out+=f'<line x1="{x_lo:.1f}" y1="{y:.1f}" x2="{x_hi:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="2"/>'
        for xv in [x_lo,x_hi]: out+=f'<line x1="{xv:.1f}" y1="{y-5:.1f}" x2="{xv:.1f}" y2="{y+5:.1f}" stroke="{c}" stroke-width="1.5"/>'
        out+=f'<circle cx="{x_m:.1f}" cy="{y:.1f}" r="4" fill="{c}"/>'
        out+=f'<text x="{x_m:.1f}" y="{y-7:.1f}" text-anchor="middle" font-size="7.5" fill="{c}" font-weight="700">{r["mean"]}</text>'
    return out+'</svg>'

boot_svg_  = stats_hist(boot["hist"], boot["edges"], PALETTE[3], w=330, h=120, mark=boot["observed_median"])
perm_svg_h = stats_hist(perm["hist"], perm["edges"], PALETTE[3], w=330, h=120, mark=perm["obs_diff"])
trend_s    = trend_line_svg(lin["points"], PALETTE[0])
ci_s       = ci_bars_svg(ci_th, w=400, h=240)
samp_s     = samp_overlay_svg(samp["n30"], samp["n300"], samp["population_mean"])

# ══════════════════════════════════════════════════════════════════════════
# CSS
# ══════════════════════════════════════════════════════════════════════════
CSS = f"""
*{{box-sizing:border-box;margin:0;padding:0}}
:root{{
  --bg:#0f1117;--bg-card:#1a1f2e;--bg-panel:#141824;--bg-nav:#0d1117;
  --border:#252d3d;--border-soft:#1e2635;
  --text:#e2e8f0;--text-muted:#8892a4;--text-dim:#4a5568;
  --accent:#38bdf8;--accent2:#f97316;--accent3:#34d399;--accent4:#a78bfa;
  --red:#fb7185;--yellow:#fbbf24;
}}
html{{scroll-behavior:smooth}}
body{{font-family:-apple-system,"Segoe UI",system-ui,sans-serif;background:var(--bg);color:var(--text);font-size:13px;line-height:1.6;min-height:100vh}}
/* ── layout ── */
.app{{display:grid;grid-template-columns:220px 1fr 230px;min-height:100vh}}
@media(max-width:900px){{.app{{grid-template-columns:1fr}} .left-panel,.right-panel{{display:none}}}}
/* ── left panel ── */
.left-panel{{background:var(--bg-nav);border-right:1px solid var(--border);position:sticky;top:0;height:100vh;overflow-y:auto;display:flex;flex-direction:column}}
.brand{{padding:18px 16px 14px;border-bottom:1px solid var(--border)}}
.brand h2{{font-size:.95rem;font-weight:700;color:var(--text);letter-spacing:-.3px}}
.brand p{{font-size:.7rem;color:var(--text-muted);margin-top:2px}}
.nav-sec{{padding:14px 10px 5px;font-size:.65rem;font-weight:700;text-transform:uppercase;letter-spacing:1.2px;color:var(--text-dim)}}
.nav-item{{display:flex;align-items:center;gap:9px;padding:9px 13px;cursor:pointer;border-radius:7px;margin:1px 6px;font-size:.82rem;color:var(--text-muted);transition:all .15s;text-decoration:none;border:1px solid transparent}}
.nav-item:hover{{background:rgba(56,189,248,.07);color:var(--text);border-color:var(--border-soft)}}
.nav-item.active{{background:rgba(56,189,248,.12);color:var(--accent);font-weight:600;border-color:rgba(56,189,248,.25)}}
.nav-item .icon{{font-size:.95rem;flex-shrink:0;width:16px;text-align:center}}
.nav-sep{{height:1px;background:var(--border);margin:8px 12px}}
.left-mini{{margin:12px 10px 0;padding:10px;background:rgba(0,0,0,.3);border:1px solid var(--border);border-radius:8px}}
.left-row{{display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid var(--border-soft);font-size:.75rem}}
.left-row:last-child{{border:none}}
.left-row .ll{{color:var(--text-muted)}}
.left-row .lv{{color:var(--text);font-weight:600;font-size:.78rem}}
/* ── center ── */
.center-panel{{background:var(--bg-panel);overflow-y:auto;padding:0}}
.section-block{{display:none;padding:22px 26px 50px}}
.section-block.active{{display:block}}
/* ── sec hero ── */
.sec-hero{{background:linear-gradient(135deg,#0d1a2e 0%,#1a2540 100%);border:1px solid var(--border);border-radius:12px;padding:20px 24px 18px;margin-bottom:20px}}
.sec-hero h1{{font-size:1.35rem;font-weight:700;color:var(--text);letter-spacing:-.3px;margin-bottom:5px}}
.sec-hero p{{color:var(--text-muted);font-size:.84rem;line-height:1.6;max-width:680px}}
.sec-hero .chips{{display:flex;gap:7px;flex-wrap:wrap;margin-top:10px}}
.sec-hero .chip{{background:rgba(56,189,248,.1);border:1px solid rgba(56,189,248,.2);border-radius:16px;padding:3px 10px;font-size:.74rem;color:var(--accent)}}
/* ── KPI strip ── */
.kpi-strip{{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px;margin-bottom:20px}}
.kpi-card{{background:var(--bg-card);border:1px solid var(--border);border-radius:8px;padding:12px 10px;text-align:center}}
.kpi-num{{font-size:1.5rem;font-weight:700;color:var(--accent);letter-spacing:-.5px}}
.kpi-lbl{{font-size:.7rem;color:var(--text-muted);margin-top:2px}}
.kpi-delta{{font-size:.72rem;font-weight:600;margin-top:4px}}
.kpi-up{{color:var(--accent3)}} .kpi-dn{{color:var(--red)}} .kpi-flat{{color:var(--text-muted)}}
/* ── blocks ── */
.block-title{{font-size:.92rem;font-weight:700;color:var(--text);border-left:3px solid var(--accent2);padding-left:9px;margin:22px 0 8px}}
.block-desc{{font-size:.82rem;color:var(--text-muted);margin-bottom:12px;line-height:1.55}}
/* ── card ── */
.card{{background:var(--bg-card);border:1px solid var(--border);border-radius:8px;padding:14px;margin-bottom:14px}}
.card-header{{display:flex;align-items:center;gap:8px;margin-bottom:9px;padding-bottom:7px;border-bottom:1px solid var(--border)}}
.card-2col{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
@media(max-width:700px){{.card-2col{{grid-template-columns:1fr}}}}
.stat-chips{{display:flex;flex-wrap:wrap;gap:6px;font-size:.74rem;color:var(--text-muted);margin-bottom:9px}}
.stat-chips span{{background:rgba(255,255,255,.04);border:1px solid var(--border);border-radius:4px;padding:1px 7px}}
.chart-pair{{display:flex;gap:12px;flex-wrap:wrap}}
.chart-pair>div{{flex:1;min-width:200px}}
.chart-label{{font-size:.71rem;color:var(--text-dim);font-weight:700;text-transform:uppercase;letter-spacing:.5px;margin-bottom:4px}}
.badge-type{{border-radius:4px;padding:1px 7px;font-size:.68rem;font-weight:700}}
/* ── data table ── */
.dt-outer{{border:1px solid var(--border);border-radius:8px;overflow:hidden;background:var(--bg-card);margin-bottom:12px}}
.dt-scroll{{overflow:auto;max-height:calc(7 * 36px + 40px)}}
table.dt{{width:100%;border-collapse:collapse;font-size:.74rem;min-width:1300px}}
table.dt thead th{{position:sticky;top:0;z-index:2;padding:8px 9px;white-space:nowrap;font-weight:700;font-size:.71rem;border-bottom:2px solid var(--border);background:#151c2d;color:var(--text)}}
table.dt thead th .col-name{{display:block;margin-bottom:2px}}
table.dt thead th .col-badge{{display:inline-block;border-radius:3px;padding:1px 5px;font-size:.63rem;font-weight:600}}
table.dt tbody tr{{border-bottom:1px solid var(--border-soft)}}
table.dt tbody tr:nth-child(odd){{background:var(--bg-card)}}
table.dt tbody tr:nth-child(even){{background:#161c2b}}
table.dt tbody tr:hover{{background:#1e2a3d}}
table.dt td{{padding:5px 9px;white-space:nowrap;max-width:200px;overflow:hidden;text-overflow:ellipsis;vertical-align:middle;color:var(--text)}}
table.dt td.col-unique{{color:{CU};font-weight:600}}
table.dt td.col-num{{color:{CN}}}
.cell-null{{color:var(--text-dim);font-style:italic}}
.bool-t{{color:var(--accent3);font-weight:700}} .bool-f{{color:var(--text-dim)}}
.scroll-hint{{text-align:right;font-size:.71rem;color:var(--text-dim);margin-top:4px;margin-bottom:14px}}
/* ── generic tables ── */
.tbl-wrap{{overflow-x:auto;margin-bottom:14px}}
table.leg,table.chk{{width:100%;border-collapse:collapse;font-size:.79rem}}
table.leg th,table.chk th{{background:#151c2d;color:var(--text-muted);padding:7px 9px;text-align:left;font-size:.74rem;white-space:nowrap;border-bottom:1px solid var(--border)}}
table.leg td,table.chk td{{padding:5px 9px;border-bottom:1px solid var(--border-soft);vertical-align:top;color:var(--text)}}
table.leg tr:nth-child(even) td,table.chk tr:nth-child(even) td{{background:rgba(255,255,255,.018)}}
table.leg tr:hover td,table.chk tr:hover td{{background:rgba(56,189,248,.05)}}
/* ── chips / badges / tags ── */
.chip-change{{display:inline-block;border-radius:4px;padding:1px 6px;font-size:.69rem;font-weight:600;margin-right:3px;white-space:nowrap}}
.chip-blue{{background:rgba(56,189,248,.12);color:var(--accent)}}
.chip-green{{background:rgba(52,211,153,.12);color:var(--accent3)}}
.chip-orange{{background:rgba(249,115,22,.12);color:var(--accent2)}}
.chip-gray{{background:rgba(255,255,255,.06);color:var(--text-muted)}}
.chip-purple{{background:rgba(167,139,250,.12);color:var(--accent4)}}
.text-green{{color:var(--accent3);font-weight:600}} .text-warn{{color:var(--red)}} .muted{{color:var(--text-muted)}} .sm{{font-size:.78rem}}
.center{{text-align:center}}
.sig-yes{{background:rgba(52,211,153,.12);color:var(--accent3);border-radius:4px;padding:1px 7px;font-size:.72rem;font-weight:700}}
.sig-no{{background:rgba(255,255,255,.06);color:var(--text-muted);border-radius:4px;padding:1px 7px;font-size:.72rem;font-weight:700}}
/* ── fix cards ── */
.fix-groups{{display:flex;flex-direction:column;gap:10px}}
.fix-group{{background:var(--bg-card);border:1px solid var(--border);border-radius:8px;overflow:hidden}}
.fix-group-title{{background:rgba(255,255,255,.03);border-bottom:1px solid var(--border);padding:7px 13px;font-weight:700;font-size:.8rem;color:var(--text)}}
.fix-card{{padding:9px 13px;border-bottom:1px solid var(--border-soft)}}
.fix-card:last-child{{border-bottom:none}}
.fix-card-top{{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:3px}}
.fix-problem{{font-weight:600;color:var(--text);font-size:.79rem}}
.fix-badge{{background:var(--accent2);color:#fff;border-radius:9px;padding:1px 7px;font-size:.7rem;white-space:nowrap;flex-shrink:0;margin-left:8px}}
.fix-action{{color:var(--accent3);font-size:.78rem;margin-bottom:3px}}
.fix-reason{{color:#a07040;font-size:.76rem;font-style:italic;background:rgba(249,115,22,.06);border-left:3px solid var(--accent2);padding:3px 8px;border-radius:2px}}
/* ── insight box ── */
.insight{{background:rgba(249,115,22,.07);border-left:3px solid var(--accent2);border-radius:4px;padding:9px 12px;margin-bottom:11px;font-size:.82rem;color:var(--text)}}
.insight strong{{color:var(--accent2)}}
.insight-blue{{background:rgba(56,189,248,.07);border-left-color:var(--accent)}}
.insight-blue strong{{color:var(--accent)}}
.insight-green{{background:rgba(52,211,153,.07);border-left-color:var(--accent3)}}
.insight-green strong{{color:var(--accent3)}}
/* ── stats stat blocks ── */
.stat-block{{background:var(--bg-card);border:1px solid var(--border);border-radius:8px;padding:14px}}
.stat-block-title{{font-size:.8rem;font-weight:700;color:var(--text);margin-bottom:10px;padding-bottom:6px;border-bottom:1px solid var(--border-soft)}}
.stat-block table{{width:100%;font-size:.8rem;border-collapse:collapse}}
.stat-block td{{padding:3px 0;border-bottom:1px solid var(--border-soft)}}
.stat-block td:last-child{{text-align:right;font-weight:700}}
.stat-block tr:last-child td{{border:none}}
/* ── right panel ── */
.right-panel{{background:var(--bg-card);border-left:1px solid var(--border);padding:16px 13px;overflow-y:auto;position:sticky;top:0;height:100vh}}
.right-section{{display:none}}
.right-section.active{{display:block}}
.rp-title{{font-size:.74rem;font-weight:700;color:var(--text);text-transform:uppercase;letter-spacing:.8px;margin-bottom:11px;padding-bottom:5px;border-bottom:1px solid var(--accent2);color:var(--accent2)}}
.rp-card{{background:rgba(255,255,255,.03);border:1px solid var(--border);border-radius:7px;padding:10px 11px;margin-bottom:10px}}
.rp-card .rp-lbl{{font-size:.68rem;color:var(--text-muted);font-weight:600;text-transform:uppercase;letter-spacing:.5px;margin-bottom:3px}}
.rp-card .rp-val{{font-size:1.25rem;font-weight:700;color:var(--accent)}}
.rp-card .rp-sub{{font-size:.7rem;color:var(--text-muted);margin-top:2px}}
.rp-sep{{height:1px;background:var(--border);margin:11px 0}}
.rp-insight{{background:rgba(249,115,22,.07);border-left:2px solid var(--accent2);padding:6px 8px;border-radius:2px;font-size:.75rem;color:var(--text);margin-bottom:9px;line-height:1.5}}
.rp-bar{{display:flex;align-items:center;gap:5px;margin-bottom:4px;font-size:.72rem}}
.rp-bar .rl{{width:60px;text-overflow:ellipsis;overflow:hidden;white-space:nowrap;color:var(--text-muted)}}
.rp-bar .rb{{flex:1;height:7px;border-radius:3px;overflow:hidden;background:rgba(255,255,255,.06)}}
.rp-bar .rf{{height:100%;border-radius:3px}}
.rp-bar .rv{{width:26px;text-align:right;color:var(--text);font-weight:600}}
/* ── profile card ── */
.profile-card{{background:linear-gradient(135deg,#0d1a2e 0%,#1a2a4a 100%);border:1px solid rgba(56,189,248,.2);border-radius:10px;padding:13px 13px 11px;margin-bottom:12px}}
.profile-avatar{{width:42px;height:42px;border-radius:50%;background:var(--accent2);display:flex;align-items:center;justify-content:center;font-size:1.1rem;font-weight:700;color:#fff;margin-bottom:9px;border:2px solid rgba(56,189,248,.3)}}
.profile-name{{font-size:.85rem;font-weight:700;color:var(--text);margin-bottom:1px}}
.profile-roll{{font-size:.7rem;color:var(--text-muted);margin-bottom:7px}}
.profile-row{{display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid rgba(255,255,255,.06);font-size:.72rem}}
.profile-row:last-child{{border:none}}
.profile-row .pl{{color:var(--text-muted)}}
.profile-row .pv{{color:var(--text);font-weight:600;text-align:right}}
.project-card{{background:rgba(255,255,255,.03);border:1px solid var(--border);border-radius:7px;padding:11px 12px;margin-bottom:11px}}
.project-title{{font-size:.78rem;font-weight:700;color:var(--text);margin-bottom:7px;padding-bottom:6px;border-bottom:1px solid var(--border)}}
.project-row{{display:flex;flex-direction:column;margin-bottom:6px}}
.project-row:last-child{{margin-bottom:0}}
.project-row .pjl{{font-size:.64rem;font-weight:700;color:var(--text-muted);text-transform:uppercase;letter-spacing:.5px;margin-bottom:1px}}
.project-row .pjv{{font-size:.76rem;color:var(--text);font-weight:600}}
.project-row a{{color:var(--accent);text-decoration:none;font-size:.73rem;word-break:break-all}}
.project-row a:hover{{text-decoration:underline}}
/* ── legend key ── */
.legend-key{{display:flex;gap:14px;margin-bottom:11px;flex-wrap:wrap}}
.legend-item{{display:flex;align-items:center;gap:5px;font-size:.78rem;color:var(--text)}}
.legend-dot{{width:9px;height:9px;border-radius:50%;flex-shrink:0}}
/* ── viz chart card ── */
.viz-card{{background:var(--bg-card);border:1px solid var(--border);border-radius:9px;padding:16px 16px 12px;margin-bottom:16px}}
.viz-card-title{{font-size:.88rem;font-weight:700;color:var(--text);margin-bottom:3px}}
.viz-card-sub{{font-size:.77rem;color:var(--text-muted);margin-bottom:12px}}
.viz-2col{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
@media(max-width:720px){{.viz-2col{{grid-template-columns:1fr}}}}
/* ── footer ── */
.footer{{text-align:center;font-size:.7rem;color:var(--text-dim);border-top:1px solid var(--border);padding-top:12px;margin-top:32px}}
code{{background:rgba(255,255,255,.07);border-radius:3px;padding:1px 4px;font-size:.78rem;font-family:monospace;color:var(--accent3)}}
"""

# ══════════════════════════════════════════════════════════════════════════
# LEFT PANEL
# ══════════════════════════════════════════════════════════════════════════
LEFT = f"""
<div class="left-panel">
  <div class="brand">
    <h2>🛍 BF Romania Analysis</h2>
    <p>Data Analysis Report</p>
  </div>
  <div class="nav-sec">Sections</div>
  <a class="nav-item active" onclick="showSection('about')" href="#"><span class="icon">📋</span> About Data</a>
  <a class="nav-item" onclick="showSection('cleaning')" href="#"><span class="icon">🧹</span> Data Cleaning</a>
  <a class="nav-item" onclick="showSection('dist')" href="#"><span class="icon">📊</span> Distribution</a>
  <a class="nav-item" onclick="showSection('corr')" href="#"><span class="icon">🔗</span> Correlation</a>
  <a class="nav-item" onclick="showSection('stats')" href="#"><span class="icon">🧮</span> Statistics</a>
  <a class="nav-item" onclick="showSection('viz')" href="#"><span class="icon">📈</span> Visualisation</a>
  <div class="nav-sep"></div>
  <div class="nav-sec">Dataset Stats</div>
  <div class="left-mini">
    <div class="left-row"><span class="ll">Rows</span><span class="lv">185</span></div>
    <div class="left-row"><span class="ll">Columns</span><span class="lv">13</span></div>
    <div class="left-row"><span class="ll">Themes</span><span class="lv">12</span></div>
    <div class="left-row"><span class="ll">Metrics</span><span class="lv">34</span></div>
    <div class="left-row"><span class="ll">Segments</span><span class="lv">83</span></div>
    <div class="left-row"><span class="ll">Years</span><span class="lv">2023–2026</span></div>
    <div class="left-row"><span class="ll">Source</span><span class="lv">MKOR/NETOPIA</span></div>
    <div class="left-row"><span class="ll">Rows Dropped</span><span class="lv" style="color:var(--accent3)">0</span></div>
    <div class="left-row"><span class="ll">Memory Saved</span><span class="lv" style="color:var(--accent3)">{mem_saved}%</span></div>
  </div>
</div>"""

# ══════════════════════════════════════════════════════════════════════════
# RIGHT PANEL
# ══════════════════════════════════════════════════════════════════════════
rp_theme_bars="".join(f'<div class="rp-bar"><span class="rl" title="{lbl}">{lbl[:10]}</span><div class="rb"><div class="rf" style="width:{min(100,int(c/23*100))}%;background:var(--accent)"></div></div><span class="rv">{c}</span></div>' for lbl,c in zip(dist["theme"]["labels"][:7],dist["theme"]["counts"][:7]))

RIGHT = f"""
<div class="right-panel">
  <!-- Always visible -->
  <div class="profile-card">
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
  </div>
  <div class="rp-sep" style="margin-top:0"></div>

  <!-- About right -->
  <div class="right-section active" id="rp-about">
    <div class="rp-title">📋 Dataset Snapshot</div>
    <div class="rp-card"><div class="rp-lbl">Survey Period</div><div class="rp-val">2023–2026</div><div class="rp-sub">4 annual BF waves</div></div>
    <div class="rp-card"><div class="rp-lbl">Structure</div><div class="rp-val">Long Format</div><div class="rp-sub">1 measurement per row</div></div>
    <div class="rp-card"><div class="rp-lbl">Columns</div><div class="rp-val">13</div><div class="rp-sub">1 ID · 4 Num · 8 Cat</div></div>
    <div class="rp-sep"></div>
    <div class="rp-title">Theme Distribution</div>
    {rp_theme_bars}
  </div>

  <!-- Cleaning right -->
  <div class="right-section" id="rp-cleaning">
    <div class="rp-title">🧹 Cleaning Scorecard</div>
    <div class="rp-card"><div class="rp-lbl">Rows Dropped</div><div class="rp-val" style="color:var(--accent3)">0</div><div class="rp-sub">All issues fixed in-place</div></div>
    <div class="rp-card"><div class="rp-lbl">Steps Run</div><div class="rp-val">30</div><div class="rp-sub">Across 8 phases</div></div>
    <div class="rp-card"><div class="rp-lbl">Memory Saved</div><div class="rp-val">{mem_saved}%</div><div class="rp-sub">92KB → 61KB</div></div>
    <div class="rp-sep"></div>
    <div class="rp-title">Key Fixes</div>
    <div class="rp-insight">🔢 <strong>6 rows</strong> — nan strings reverted</div>
    <div class="rp-insight">🔤 <strong>8 rows</strong> — NETOPIA/MKOR casing</div>
    <div class="rp-insight">❓ <strong>16 rows</strong> — base_n flagged</div>
    <div class="rp-insight">📝 <strong>28 rows</strong> — notes filled</div>
    <div class="rp-insight">📊 <strong>2 rows</strong> — outliers flagged</div>
  </div>

  <!-- Distribution right -->
  <div class="right-section" id="rp-dist">
    <div class="rp-title">📊 Distribution Notes</div>
    <div class="rp-card"><div class="rp-lbl">value column</div><div class="rp-val" style="font-size:.95rem">Right-skewed</div><div class="rp-sub">RON rows (2000+) pull mean up</div></div>
    <div class="rp-card"><div class="rp-lbl">base_n range</div><div class="rp-val" style="font-size:.95rem">55–1000</div><div class="rp-sub">Small bases indicative only</div></div>
    <div class="rp-card"><div class="rp-lbl">year</div><div class="rp-val" style="font-size:.95rem">Near-uniform</div><div class="rp-sub">32–70 rows per wave</div></div>
    <div class="rp-sep"></div>
    <div class="rp-title">Theme Counts</div>
    {rp_theme_bars}
  </div>

  <!-- Correlation right -->
  <div class="right-section" id="rp-corr">
    <div class="rp-title">🔗 Key Findings</div>
    <div class="rp-insight"><strong>Numeric r ≈ 0</strong> — columns are independent structural dimensions</div>
    <div class="rp-insight"><strong>theme ↔ source: 0.95</strong> — near-perfect categorical tie</div>
    <div class="rp-insight"><strong>Buyer intent</strong> 57%→70%: strongest trend</div>
    <div class="rp-sep"></div>
    <div class="rp-title">Cramér's V</div>
    {"".join(f'<div class="rp-bar"><span class="rl">{c["col1"][:6]}↔{c["col2"][:3]}</span><div class="rb"><div class="rf" style="width:{int(c["cramers_v"]*100)}%;background:{"var(--accent3)" if c["cramers_v"]>0.5 else "var(--accent2)"}"></div></div><span class="rv">{c["cramers_v"]}</span></div>' for c in corr["cramers_v"])}
  </div>

  <!-- Statistics right -->
  <div class="right-section" id="rp-stats">
    <div class="rp-title">🧮 Stats Summary</div>
    <div class="rp-card"><div class="rp-lbl">% rows analysed</div><div class="rp-val">159</div><div class="rp-sub">Homogeneous unit group</div></div>
    <div class="rp-card"><div class="rp-lbl">Overall mean</div><div class="rp-val">{d_pct['mean']}%</div><div class="rp-sub">95% CI: [{ci_all['lower']}%, {ci_all['upper']}%]</div></div>
    <div class="rp-card"><div class="rp-lbl">Distribution</div><div class="rp-val" style="font-size:.88rem">{d_pct['skew_label']}</div><div class="rp-sub">D'Agostino p={norm['p_value']}</div></div>
    <div class="rp-sep"></div>
    <div class="rp-title">Test Results</div>
    <div class="rp-insight">✅ <strong>ANOVA:</strong> F={anova['f_stat']}, η²={anova['eta_sq']}</div>
    <div class="rp-insight">✅ <strong>t-test:</strong> {'Significant' if tt['significant'] else 'Not sig.'} (d={tt['cohens_d']})</div>
    <div class="rp-insight">✅ <strong>Trend:</strong> +{lin['slope']}pp/yr, R²={lin['r_sq']}</div>
    <div class="rp-insight">❌ <strong>Barriers trend:</strong> p={ns['p_value']} — not significant</div>
  </div>

  <!-- Visualisation right -->
  <div class="right-section" id="rp-viz">
    <div class="rp-title">📈 Chart Index</div>
    <div class="rp-insight">1. Purchase Intent Trend (line)</div>
    <div class="rp-insight">2. Intent vs Actual Purchase (dual line)</div>
    <div class="rp-insight">3. Channel Mix (stacked bar)</div>
    <div class="rp-insight">4. Top Product Categories (h-bar)</div>
    <div class="rp-insight">5. Avg Budget by Year (bar)</div>
    <div class="rp-insight">6. Barriers Trend (grouped bar)</div>
    <div class="rp-insight">7. Info Sources (grouped bar)</div>
    <div class="rp-insight">8. Theme × Year Heatmap</div>
    <div class="rp-insight">9. Satisfaction Breakdown (stacked)</div>
    <div class="rp-insight">10. Discount vs Budget (dual line)</div>
    <div class="rp-insight">11. Planning Horizon (bar)</div>
    <div class="rp-insight">12. NETOPIA BF Multiplier (bar)</div>
  </div>
</div>"""

# ══════════════════════════════════════════════════════════════════════════
# SECTION: ABOUT
# ══════════════════════════════════════════════════════════════════════════
ABOUT = f"""
<div class="section-block active" id="sec-about">
  <div class="sec-hero">
    <h1>📋 About This Data</h1>
    <p>Black Friday consumer behaviour trends in Romania (2023–2026), compiled from MKOR annual consumer surveys and NETOPIA Payments transaction data.</p>
    <div class="chips">
      <span class="chip">📅 {years_str}</span>
      <span class="chip">📊 185 rows × 13 cols</span>
      <span class="chip">🏠 12 themes</span>
      <span class="chip">Long (tidy) format</span>
    </div>
  </div>

  <div class="card" style="line-height:1.75;font-size:.86rem">
    <p style="margin-bottom:10px">This dataset is a <strong>structured survey-based longitudinal panel</strong> tracking how Romanian consumers think about, plan for, and behave during Black Friday — from 2023 through 2026. Compiled by <strong>MKOR Consulting & Research</strong> (~1,000 respondents per wave) in collaboration with <strong>NETOPIA Payments</strong>.</p>
    <p style="margin-bottom:10px">Organised in <strong>long (tidy) format</strong>: every row is one measurement — one metric, for one segment, in one year. There are <strong>12 research themes</strong> (Purchase Intent, Budget, Satisfaction, Channels, Barriers, etc.) each broken into specific metrics and audience segments.</p>
    <p style="margin-bottom:8px"><strong style="color:var(--accent2)">Questions this data answers:</strong></p>
    <ul style="padding-left:18px;display:grid;grid-template-columns:1fr 1fr;gap:4px 20px;font-size:.84rem;color:var(--text-muted)">
      <li>Are more Romanians planning to buy at Black Friday each year?</li>
      <li>How large a discount converts an undecided shopper?</li>
      <li>Is online shopping growing or is hybrid taking over?</li>
      <li>What are the top product categories people want to buy?</li>
      <li>What stops non-buyers — distrust, tight budgets, or caution?</li>
      <li>How does BF-day card volume compare to a normal day?</li>
    </ul>
  </div>

  <div class="kpi-strip">{kpi_html}</div>

  <div class="block-title">Data Table</div>
  <div class="block-desc">All 185 rows — first 7 visible, scroll ↕ for more, scroll ↔ for all 13 columns.</div>
  <div class="legend-key">
    <div class="legend-item"><div class="legend-dot" style="background:{CU}"></div><strong style="color:{CU}">Unique ID</strong></div>
    <div class="legend-item"><div class="legend-dot" style="background:{CN}"></div><strong style="color:{CN}">Numerical</strong></div>
    <div class="legend-item"><div class="legend-dot" style="background:{CC}"></div><strong style="color:{CC}">Categorical</strong></div>
  </div>
  <div class="dt-outer"><div class="dt-scroll" id="dtScroll"><table class="dt"><thead id="thead"></thead><tbody id="tbody"></tbody></table></div></div>
  <div class="scroll-hint" id="scrollHint"></div>

  <div class="block-title">Column Descriptions</div>
  <div class="tbl-wrap">
    <table class="leg"><thead><tr><th>Column</th><th>Type</th><th>dtype</th><th class="center">Unique</th><th class="center">Nulls</th><th>Description</th></tr></thead>
    <tbody>{legend_rows}</tbody></table>
  </div>
  <div class="footer">Made with IBM Bob</div>
</div>"""

# ══════════════════════════════════════════════════════════════════════════
# SECTION: CLEANING
# ══════════════════════════════════════════════════════════════════════════
CLEANING = f"""
<div class="section-block" id="sec-cleaning">
  <div class="sec-hero">
    <h1>🧹 Data Cleaning</h1>
    <p>Full 8-phase pipeline — type coercion, missing-value strategy, deduplication, text standardisation, range validation, outlier classification, and memory optimisation. <strong>0 rows dropped.</strong></p>
    <div class="chips">
      <span class="chip">30 steps</span><span class="chip">0 rows dropped</span>
      <span class="chip">+2 flag columns</span><span class="chip">{mem_saved}% memory saved</span>
    </div>
  </div>
  <div class="insight"><strong>Verdict:</strong> Dataset is high-quality. All issues resolved in-place. Main fixes: type coercion, restoring NETOPIA/MKOR casing, separating data value from unit label, adding flag columns, category dtype.</div>
  <div class="block-title">Before vs After — Column Profile</div>
  <div class="tbl-wrap"><table class="chk">
    <thead><tr><th>Column</th><th>dtype Before</th><th>dtype After</th><th class="center">Nulls Before</th><th class="center">Nulls After</th><th>Change</th><th>Action</th></tr></thead>
    <tbody>{check_rows}</tbody>
  </table></div>
  <div class="block-title">What Was Fixed & Why</div>
  <div class="fix-groups">{fix_cards}</div>
  <div class="block-title" style="margin-top:20px">Duplicate Check</div>
  <div class="tbl-wrap"><table class="leg"><thead><tr><th>Check</th><th>Key</th><th>Found</th><th>Decision</th></tr></thead><tbody>
    <tr><td>Exact duplicates</td><td>All 11 original columns</td><td><strong style="color:var(--accent3)">0</strong></td><td>No action needed</td></tr>
    <tr><td>Near-duplicates</td><td><code>theme + metric + segment + year</code></td><td><strong style="color:var(--accent3)">0</strong></td><td>Confirms correct tidy long format</td></tr>
  </tbody></table></div>
  <div class="block-title">Range Checks</div>
  <div class="tbl-wrap"><table class="leg"><thead><tr><th>Unit</th><th>Rule</th><th>Violations</th><th>Result</th></tr></thead><tbody>
    <tr><td><code>%</code></td><td>0–100</td><td>0</td><td><strong style="color:var(--accent3)">✔ PASS</strong></td></tr>
    <tr><td><code>RON</code></td><td>&gt;0</td><td>0</td><td><strong style="color:var(--accent3)">✔ PASS</strong></td></tr>
    <tr><td><code>weeks</code></td><td>(0,52]</td><td>0</td><td><strong style="color:var(--accent3)">✔ PASS</strong></td></tr>
    <tr><td><code>score (max 7)</code></td><td>1–7</td><td>0</td><td><strong style="color:var(--accent3)">✔ PASS</strong></td></tr>
    <tr><td><code>year</code></td><td>&#123;2023–2026&#125;</td><td>0</td><td><strong style="color:var(--accent3)">✔ PASS</strong></td></tr>
  </tbody></table></div>
  <div class="block-title">Outlier Decisions</div>
  <div class="insight"><strong>IQR method per unit group.</strong> 2 outliers: both REAL EXTREME published values → KEEP + FLAG.</div>
  <div class="tbl-wrap"><table class="leg"><thead><tr><th>Row</th><th>Unit</th><th>Value</th><th>Segment</th><th>Class</th><th>Decision</th><th>Rationale</th></tr></thead><tbody>
    <tr><td>179</td><td><code>% change</code></td><td><strong>8.0</strong></td><td>Active merchants</td><td><span class="chip-change chip-orange">REAL EXTREME</span></td><td><strong style="color:var(--accent3)">KEEP+FLAG</strong></td><td class="sm muted">3-row group inflates IQR sensitivity; correct NETOPIA value</td></tr>
    <tr><td>182</td><td><code>RON</code></td><td><strong>400.0</strong></td><td>NETOPIA avg tx value</td><td><span class="chip-change chip-orange">REAL EXTREME</span></td><td><strong style="color:var(--accent3)">KEEP+FLAG</strong></td><td class="sm muted">+60% vs annual avg — correct published payment figure</td></tr>
  </tbody></table></div>
  <div class="footer">Made with IBM Bob</div>
</div>"""

# ══════════════════════════════════════════════════════════════════════════
# SECTION: DISTRIBUTION
# ══════════════════════════════════════════════════════════════════════════
DIST = f"""
<div class="section-block" id="sec-dist">
  <div class="sec-hero">
    <h1>📊 Data Distribution</h1>
    <p>Column-level distribution analysis. Numerical: histogram + box plot with skew classification. Categorical: value-count bar charts. All from cleaned dataset.</p>
    <div class="chips">
      <span class="chip">4 numerical columns</span><span class="chip">7 categorical columns</span>
      <span class="chip">Sturges binning</span><span class="chip">IQR outlier markers</span>
    </div>
  </div>
  <div class="block-title">Numerical Columns — Histogram + Box Plot</div>
  <div class="block-desc">Box legend: ▌ median &nbsp; ◆ mean (orange) &nbsp; ○ outliers (red)</div>
  <div class="card-2col">{num_dist_cards}</div>
  <div class="block-title" style="margin-top:4px">Categorical Columns — Value Counts</div>
  <div class="card-2col">{cat_dist_cards}</div>
  <div class="footer">Made with IBM Bob</div>
</div>"""

# ══════════════════════════════════════════════════════════════════════════
# SECTION: CORRELATION
# ══════════════════════════════════════════════════════════════════════════
pb_flag=corr["value_vs_base_n_missing"]; po_flag=corr["value_vs_value_outlier_flag"]

CORR = f"""
<div class="section-block" id="sec-corr">
  <div class="sec-hero">
    <h1>🔗 Data Correlation</h1>
    <p>Pearson & Spearman numeric matrices, Cramér's V categorical associations, point-biserial tests, year × theme heatmap, and purchase intent trend.</p>
    <div class="chips">
      <span class="chip">Pearson r (linear)</span><span class="chip">Spearman ρ (rank)</span>
      <span class="chip">Cramér's V (categorical)</span><span class="chip">Point-biserial (flag cols)</span>
    </div>
  </div>
  <div class="block-title">Numeric Correlation Matrices</div>
  <div class="block-desc">Blue = positive · Red = negative · Dark = near-zero. All 4 numeric columns are independent structural dimensions — near-zero correlations expected.</div>
  <div class="viz-2col">
    <div class="card"><div class="card-header"><strong>Pearson (r)</strong></div>{pc}</div>
    <div class="card"><div class="card-header"><strong>Spearman (ρ)</strong></div>{sc}</div>
  </div>
  <div class="block-title">Categorical Associations — Cramér's V</div>
  <div class="tbl-wrap"><table class="leg">
    <thead><tr><th>Column 1</th><th>Column 2</th><th class="center">Cramér's V</th><th>Bar</th><th>Strength</th></tr></thead>
    <tbody>{cramers_rows}</tbody>
  </table></div>
  <div class="block-title">Point-Biserial: value vs Flag Columns</div>
  <div class="viz-2col">
    <div class="card"><div class="card-header"><strong>value vs base_n_missing</strong></div>
      <div class="kpi-strip" style="margin-bottom:0">
        <div class="kpi-card"><div class="kpi-num" style="font-size:1.1rem">{pb_flag["r"]}</div><div class="kpi-lbl">r</div></div>
        <div class="kpi-card"><div class="kpi-num" style="font-size:1.1rem">{pb_flag["p"]}</div><div class="kpi-lbl">p-value</div></div>
        <div class="kpi-card"><div class="kpi-num" style="font-size:1.1rem">{"Yes" if pb_flag["significant"] else "No"}</div><div class="kpi-lbl">Significant</div></div>
      </div>
    </div>
    <div class="card"><div class="card-header"><strong>value vs value_outlier_flag</strong></div>
      <div class="kpi-strip" style="margin-bottom:0">
        <div class="kpi-card"><div class="kpi-num" style="font-size:1.1rem">{po_flag["r"]}</div><div class="kpi-lbl">r</div></div>
        <div class="kpi-card"><div class="kpi-num" style="font-size:1.1rem">{po_flag["p"]}</div><div class="kpi-lbl">p-value</div></div>
        <div class="kpi-card"><div class="kpi-num" style="font-size:1.1rem">{"Yes" if po_flag["significant"] else "No"}</div><div class="kpi-lbl">Significant</div></div>
      </div>
    </div>
  </div>
  <div class="block-title">Year × Theme Heatmap</div>
  <div class="card">{hm}</div>
  <div class="footer">Made with IBM Bob</div>
</div>"""

# ══════════════════════════════════════════════════════════════════════════
# SECTION: STATISTICS
# ══════════════════════════════════════════════════════════════════════════
STATS = f"""
<div class="section-block" id="sec-stats">
  <div class="sec-hero">
    <h1>🧮 Statistics</h1>
    <p>Descriptive stats, confidence intervals, hypothesis tests, and sampling theory — all computed in Python. Analyses on <strong>% unit rows</strong> (n=159) for unit homogeneity.</p>
    <div class="chips">
      <span class="chip">Descriptive + CV per theme</span><span class="chip">95% CI (t + bootstrap)</span>
      <span class="chip">Normality (D'Agostino)</span><span class="chip">t-test · ANOVA · Permutation</span>
    </div>
  </div>

  <div class="block-title">1. Overall Descriptive Statistics (% rows)</div>
  <div class="viz-2col">
    <div class="stat-block"><div class="stat-block-title">Central Tendency & Spread</div>
      <table><tr><td style="color:var(--text-muted)">Mean</td><td>{d_pct['mean']}%</td></tr>
      <tr><td style="color:var(--text-muted)">Median</td><td>{d_pct['median']}%</td></tr>
      <tr><td style="color:var(--text-muted)">Mode</td><td>{d_pct['mode']}%</td></tr>
      <tr><td style="color:var(--text-muted)">Std Dev</td><td>{d_pct['std']}%</td></tr>
      <tr><td style="color:var(--text-muted)">IQR</td><td>{d_pct['iqr']}%</td></tr>
      <tr><td style="color:var(--text-muted)">Range</td><td>{d_pct['range']}%</td></tr>
      <tr><td style="color:var(--text-muted)">Min / Max</td><td>{d_pct['min']} – {d_pct['max']}%</td></tr></table>
    </div>
    <div class="stat-block"><div class="stat-block-title">Shape & Percentiles</div>
      <table><tr><td style="color:var(--text-muted)">Skewness</td><td style="color:{"var(--red)" if abs(d_pct["skewness"])>0.5 else "var(--accent3)"}">{d_pct['skewness']} ({d_pct['skew_label']})</td></tr>
      <tr><td style="color:var(--text-muted)">Kurtosis</td><td>{d_pct['kurtosis']}</td></tr>
      <tr><td style="color:var(--text-muted)">P10 / P25</td><td>{d_pct['p10']} / {d_pct['p25']}%</td></tr>
      <tr><td style="color:var(--text-muted)">P50 (median)</td><td>{d_pct['median']}%</td></tr>
      <tr><td style="color:var(--text-muted)">P75 / P90</td><td>{d_pct['p75']} / {d_pct['p90']}%</td></tr>
      <tr><td style="color:var(--text-muted)">P95</td><td>{d_pct['p95']}%</td></tr></table>
    </div>
  </div>

  <div class="block-title">2. Per-Theme Descriptive Statistics & CV</div>
  <div class="tbl-wrap"><table class="leg">
    <thead><tr><th>Theme</th><th>n</th><th>Mean%</th><th>Median%</th><th>Std</th><th>Range</th><th>CV%</th><th>Consistency</th></tr></thead>
    <tbody>{desc_rows}</tbody>
  </table></div>

  <div class="block-title">3. Percentile Table by Theme (% rows)</div>
  <div class="tbl-wrap"><table class="leg">
    <thead><tr><th>Theme</th><th>n</th><th>P10</th><th>P25</th><th>P50</th><th>P75</th><th>P90</th></tr></thead>
    <tbody>{pctile_rows}</tbody>
  </table></div>

  <div class="block-title">4. Skewness & Kurtosis by Unit Group</div>
  <div class="tbl-wrap"><table class="leg">
    <thead><tr><th>Unit</th><th>n</th><th>Mean</th><th>Median</th><th>Skewness</th><th>Kurtosis</th><th>Skew Label</th><th>Kurt Label</th></tr></thead>
    <tbody>{skew_rows}</tbody>
  </table></div>

  <div class="block-title">5. Normality Test — D'Agostino K²</div>
  <div class="card">
    <div class="kpi-strip" style="margin-bottom:12px">
      <div class="kpi-card"><div class="kpi-num" style="font-size:1rem">{norm['stat']}</div><div class="kpi-lbl">Test Statistic</div></div>
      <div class="kpi-card"><div class="kpi-num" style="font-size:1rem;color:var(--red)">{norm['p_value']}</div><div class="kpi-lbl">p-value</div></div>
      <div class="kpi-card"><div class="kpi-num" style="font-size:1rem;color:{"var(--accent3)" if norm["normal"] else "var(--red)"}">{"Normal" if norm["normal"] else "Not Normal"}</div><div class="kpi-lbl">Verdict</div></div>
    </div>
    <div class="insight {'insight-green' if norm['normal'] else ''}">{norm['verdict']}</div>
  </div>

  <div class="block-title">6. 95% Confidence Intervals per Theme</div>
  <div class="block-desc">Overall: mean = {ci_all['mean']}% [{ci_all['lower']}%, {ci_all['upper']}%] ± {ci_all['margin']}%</div>
  <div class="card">{ci_s}</div>

  <div class="block-title">7. Bootstrap CI for Median + 8. Permutation Test</div>
  <div class="viz-2col">
    <div class="card">
      <div class="card-header"><strong>Bootstrap Median CI</strong> (5,000 samples)</div>
      {boot_svg_}
      <div class="stat-chips" style="margin-top:8px">
        <span>Observed median: {boot['observed_median']}%</span>
        <span>95% CI: [{boot['boot_lower']}%, {boot['boot_upper']}%]</span>
      </div>
    </div>
    <div class="card">
      <div class="card-header"><strong>Permutation Test</strong> (10,000 shuffles)</div>
      {perm_svg_h}
      <div class="stat-chips" style="margin-top:8px">
        <span>Obs diff: {perm['observed_diff']}%</span>
        <span>p={perm['p_value']}</span>
        <span>{sig_b(perm['significant'])}</span>
      </div>
    </div>
  </div>

  <div class="block-title">9. Welch's t-test + 10. One-Way ANOVA</div>
  <div class="viz-2col">
    <div class="card">
      <div class="card-header"><strong>t-test: Satisfaction vs Barriers</strong></div>
      <div class="kpi-strip" style="margin-bottom:10px">
        <div class="kpi-card"><div class="kpi-num" style="font-size:1rem">{tt['mean_a']}%</div><div class="kpi-lbl">Satisfaction</div></div>
        <div class="kpi-card"><div class="kpi-num" style="font-size:1rem">{tt['mean_b']}%</div><div class="kpi-lbl">Barriers</div></div>
        <div class="kpi-card"><div class="kpi-num" style="font-size:1rem">{tt['t_stat']}</div><div class="kpi-lbl">t-stat</div></div>
      </div>
      <div class="stat-chips">{sig_b(tt['significant'])} {eff_b(tt['effect'])} <span>d={tt['cohens_d']}</span> <span>p={tt['p_value']}</span></div>
    </div>
    <div class="card">
      <div class="card-header"><strong>One-Way ANOVA: All 12 Themes</strong></div>
      <div class="kpi-strip" style="margin-bottom:10px">
        <div class="kpi-card"><div class="kpi-num">{anova['f_stat']}</div><div class="kpi-lbl">F-stat</div></div>
        <div class="kpi-card"><div class="kpi-num" style="color:var(--red)">&lt;0.001</div><div class="kpi-lbl">p-value</div></div>
        <div class="kpi-card"><div class="kpi-num">{anova['eta_sq']}</div><div class="kpi-lbl">η²</div></div>
      </div>
      <div class="stat-chips">{sig_b(anova['significant'])} {eff_b(anova['effect'])}</div>
    </div>
  </div>

  <div class="block-title">11. Not-Significant Example + 12. Linear Trend</div>
  <div class="viz-2col">
    <div class="card">
      <div class="card-header"><strong>Year vs Barriers % — NOT Significant</strong></div>
      <div class="insight insight-blue"><strong>p = {ns['p_value']}</strong> — {ns['verdict']}</div>
    </div>
    <div class="card">
      <div class="card-header"><strong>Year → Buyer Intent (Linear Regression)</strong></div>
      {trend_s}
      <div class="stat-chips"><span>Slope: +{lin['slope']}pp/yr</span><span>R²={lin['r_sq']}</span><span>r={lin['r']}</span><span>p={lin['p_value']}</span></div>
    </div>
  </div>

  <div class="block-title">13. Sampling Demo — Central Limit Theorem</div>
  <div class="card">
    {samp_s}
    <div class="stat-chips" style="margin-top:8px">
      <span style="color:#f97316">n=30 SE: ±{samp['n30']['std']}%</span>
      <span style="color:{PALETTE[0]}">n=300 SE: ±{samp['n300']['std']}%</span>
      <span style="color:var(--accent3)">True mean: {samp['population_mean']}%</span>
    </div>
  </div>
  <div class="footer">Made with IBM Bob</div>
</div>"""

# ══════════════════════════════════════════════════════════════════════════
# SECTION: VISUALISATION
# ══════════════════════════════════════════════════════════════════════════
VIZ = f"""
<div class="section-block" id="sec-viz">
  <div class="sec-hero">
    <h1>📈 Visualisation</h1>
    <p>12 charts telling the story of Black Friday behaviour in Romania. Every chart has a finding-first title, labelled axes, and sorted/highlighted bars. All generated by Python from the cleaned dataset.</p>
    <div class="chips">
      <span class="chip">Line + area charts</span><span class="chip">Stacked bars</span>
      <span class="chip">Horizontal sorted bars</span><span class="chip">Grouped bars</span>
      <span class="chip">Heatmap</span><span class="chip">Dual-axis</span>
    </div>
  </div>

  <div class="kpi-strip">{kpi_html}</div>

  <!-- Row 1 -->
  <div class="viz-2col">
    <div class="viz-card">
      <div class="viz-card-title">{V["chart1_intent_trend"]["title"]}</div>
      <div class="viz-card-sub">{V["chart1_intent_trend"]["subtitle"]}</div>
      {c1}
      <div class="chart-label" style="margin-top:8px">Buyer intent (blue) climbed from 57% → 70%; undecided (orange) fell from 34% → 24%</div>
    </div>
    <div class="viz-card">
      <div class="viz-card-title">{V["chart2_intent_vs_actual"]["title"]}</div>
      <div class="viz-card-sub">{V["chart2_intent_vs_actual"]["subtitle"]}</div>
      {c2}
      <div class="chart-label" style="margin-top:8px">Actual purchase consistently exceeds stated intent — conversion gap reflects impulse buys at BF</div>
    </div>
  </div>

  <!-- Row 2 -->
  <div class="viz-card">
    <div class="viz-card-title">{V["chart3_channels"]["title"]}</div>
    <div class="viz-card-sub">{V["chart3_channels"]["subtitle"]}</div>
    {c3}
  </div>

  <!-- Row 3 -->
  <div class="viz-2col">
    <div class="viz-card">
      <div class="viz-card-title">{V["chart4_categories"]["title"]}</div>
      <div class="viz-card-sub">{V["chart4_categories"]["subtitle"]}</div>
      {c4}
    </div>
    <div class="viz-card">
      <div class="viz-card-title">{V["chart5_budget"]["title"]}</div>
      <div class="viz-card-sub">{V["chart5_budget"]["subtitle"]}</div>
      {c5}
    </div>
  </div>

  <!-- Row 4 -->
  <div class="viz-2col">
    <div class="viz-card">
      <div class="viz-card-title">{V["chart6_barriers"]["title"]}</div>
      <div class="viz-card-sub">{V["chart6_barriers"]["subtitle"]}</div>
      {c6}
    </div>
    <div class="viz-card">
      <div class="viz-card-title">{V["chart7_info_sources"]["title"]}</div>
      <div class="viz-card-sub">{V["chart7_info_sources"]["subtitle"]}</div>
      {c7}
    </div>
  </div>

  <!-- Row 5: Heatmap -->
  <div class="viz-card">
    <div class="viz-card-title">{V["chart8_heatmap"]["title"]}</div>
    <div class="viz-card-sub">{V["chart8_heatmap"]["subtitle"]}</div>
    {c8}
  </div>

  <!-- Row 6 -->
  <div class="viz-2col">
    <div class="viz-card">
      <div class="viz-card-title">{V["chart9_satisfaction"]["title"]}</div>
      <div class="viz-card-sub">{V["chart9_satisfaction"]["subtitle"]}</div>
      {c9}
    </div>
    <div class="viz-card">
      <div class="viz-card-title">{V["chart10_discount_budget"]["title"]}</div>
      <div class="viz-card-sub">{V["chart10_discount_budget"]["subtitle"]}</div>
      {c10}
    </div>
  </div>

  <!-- Row 7 -->
  <div class="viz-2col">
    <div class="viz-card">
      <div class="viz-card-title">{V["chart11_planning"]["title"]}</div>
      <div class="viz-card-sub">{V["chart11_planning"]["subtitle"]}</div>
      {c11}
    </div>
    <div class="viz-card">
      <div class="viz-card-title">{V["chart12_netopia"]["title"]}</div>
      <div class="viz-card-sub">{V["chart12_netopia"]["subtitle"]}</div>
      {c12}
    </div>
  </div>

  <div class="footer">Made with IBM Bob</div>
</div>"""

# ══════════════════════════════════════════════════════════════════════════
# JAVASCRIPT
# ══════════════════════════════════════════════════════════════════════════
JS = f"""
<script>
function showSection(id) {{
  document.querySelectorAll('.section-block').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.right-section').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
  document.getElementById('sec-' + id).classList.add('active');
  document.getElementById('rp-' + id).classList.add('active');
  event.currentTarget.classList.add('active');
}}
const DATA={rows_json}, COL_TYPES={col_types_js}, COLS={cols_js};
const BC={{unique:"{CU}",num:"{CN}",cat:"{CC}"}};
const BL={{unique:"ID",num:"NUM",cat:"CAT"}};
const thead=document.getElementById("thead");
const hrow=document.createElement("tr");
COLS.forEach(col=>{{
  const th=document.createElement("th");
  const ct=COL_TYPES[col]||"cat";
  th.innerHTML=`<span class="col-name">${{col}}</span><span class="col-badge" style="background:${{BC[ct]}}22;color:${{BC[ct]}}">${{BL[ct]}}</span>`;
  th.title=col; hrow.appendChild(th);
}});
thead.appendChild(hrow);
const tbody=document.getElementById("tbody");
DATA.forEach(row=>{{
  const tr=document.createElement("tr");
  COLS.forEach(col=>{{
    const td=document.createElement("td");
    const ct=COL_TYPES[col]||"cat";
    const val=row[col];
    if(val===null||val===undefined) td.innerHTML='<span class="cell-null">null</span>';
    else if(typeof val==="boolean") td.innerHTML=val?'<span class="bool-t">True</span>':'<span class="bool-f">False</span>';
    else td.textContent=val;
    td.classList.add("col-"+ct); td.title=val!==null?String(val):"null";
    tr.appendChild(td);
  }});
  tbody.appendChild(tr);
}});
const scroll=document.getElementById("dtScroll");
const hint=document.getElementById("scrollHint");
function updateHint(){{
  const vis=Math.round(scroll.scrollTop/36);
  hint.textContent=`Rows ${{vis+1}}–${{Math.min(vis+7,DATA.length)}} of ${{DATA.length}} · scroll ↕ for more · scroll ↔ for all columns`;
}}
scroll.addEventListener("scroll",updateHint); updateHint();
</script>"""

# ══════════════════════════════════════════════════════════════════════════
# ASSEMBLE
# ══════════════════════════════════════════════════════════════════════════
HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Black Friday Romania &#8212; Full Data Report</title>
<style>{CSS}</style>
</head>
<body>
<div class="app">
{LEFT}
<div class="center-panel">
{ABOUT}
{CLEANING}
{DIST}
{CORR}
{STATS}
{VIZ}
</div>
{RIGHT}
</div>
{JS}
</body>
</html>"""

out_path = r"c:\IBM\report_unified.html"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(HTML)
print(f"Written: {out_path}  ({len(HTML):,} chars)")
