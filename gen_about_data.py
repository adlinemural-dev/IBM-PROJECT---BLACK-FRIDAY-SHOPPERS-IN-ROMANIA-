"""
Generates about_data.html — the "About Data" section.
Embeds all 185 rows as JSON; JS renders them with virtual scroll
(first 7 rows visible, rest scrollable in a fixed-height tbody).
"""
import pandas as pd, json, math

df = pd.read_csv(r"c:\IBM\Black_Friday_Trends_in_Romania_clean.csv")

# ── Column classification ───────────────────────────────────────────────────
# unique_id  = row_id  (every value unique)
# categorical = theme, metric, segment, unit, source, note, base_n_missing,
#               value_outlier_flag
# numerical   = year, value, base_n, slide

UNIQUE_COLS  = {"row_id"}
NUM_COLS     = {"year", "value", "base_n", "slide"}
CAT_COLS     = {"theme", "metric", "segment", "unit", "source",
                "note", "base_n_missing", "value_outlier_flag"}

# colour palette
COL_UNIQUE = "#7c5cd8"   # purple
COL_NUM    = "#1a7abf"   # blue
COL_CAT    = "#1f8c5a"   # green

# ── Column descriptions ─────────────────────────────────────────────────────
COL_DESC = {
    "row_id":             "Unique integer identifier for each data row (surrogate key).",
    "theme":              "High-level topic grouping the metric belongs to (12 unique themes, e.g. Purchase Intent, Budget, Satisfaction).",
    "metric":             "Exact question or measurement label as published in the MKOR/NETOPIA survey slides (34 unique metrics).",
    "segment":            "Sub-group within the metric — e.g. buyer type, channel, product category, or barrier reason (83 unique segments).",
    "year":               "Survey wave year the data point was collected (2023, 2024, 2025, or 2026).",
    "value":              "Numeric measurement result — could be a percentage, RON amount, weeks, score, multiplier or index depending on unit.",
    "unit":               "Unit of measurement for the value column (%, RON, weeks, score (max 7), x, % change, % of price, hour, index, items).",
    "base_n":             "Survey sample size (number of respondents) the percentage or average is based on; NaN for NETOPIA payment aggregates.",
    "source":             "Data provider: MKOR Survey, MKOR × NETOPIA Study, or NETOPIA Payments (via MKOR).",
    "slide":              "Reference slide number in the original MKOR/NETOPIA presentation deck.",
    "note":               "Methodological annotation or comparability warning attached to the data point; '—' means no note.",
    "base_n_missing":     "Flag (True/False) indicating rows where base_n is NaN by design — these are NETOPIA payment rows without a survey N.",
    "value_outlier_flag": "Flag (True/False) marking statistically extreme values (IQR method per unit group); classified REAL EXTREME — not errors.",
}

# ── Dataset-level stats ─────────────────────────────────────────────────────
n_rows   = len(df)
n_cols   = len(df.columns)
n_themes = df["theme"].nunique()
n_years  = df["year"].nunique()
years    = sorted(df["year"].unique())
sources  = sorted(df["source"].unique())
null_total = int(df.isnull().sum().sum())

# ── Serialise all rows for JS ───────────────────────────────────────────────
rows_json = json.dumps(df.astype(object).where(df.notna(), None).to_dict(orient="records"),
                       ensure_ascii=False)

# ── Build column-type JSON for JS header colouring ─────────────────────────
col_types = {}
for c in df.columns:
    if c in UNIQUE_COLS:
        col_types[c] = "unique"
    elif c in NUM_COLS:
        col_types[c] = "num"
    else:
        col_types[c] = "cat"

col_types_json = json.dumps(col_types)
cols_json      = json.dumps(list(df.columns))

# ── Column description table rows (HTML) ────────────────────────────────────
legend_rows = ""
for col in df.columns:
    if col in UNIQUE_COLS:
        badge_col = COL_UNIQUE
        badge_txt = "Unique ID"
    elif col in NUM_COLS:
        badge_col = COL_NUM
        badge_txt = "Numerical"
    else:
        badge_col = COL_CAT
        badge_txt = "Categorical"

    desc  = COL_DESC.get(col, "")
    n_uniq = df[col].nunique()
    dtype  = str(df[col].dtype)
    null_c = int(df[col].isnull().sum())
    null_s = f'<span style="color:#c0392b">{null_c}</span>' if null_c > 0 else "0"

    legend_rows += f"""
<tr>
  <td><code>{col}</code></td>
  <td><span class="badge" style="background:{badge_col}">{badge_txt}</span></td>
  <td><code style="color:#57606a">{dtype}</code></td>
  <td style="text-align:center">{n_uniq}</td>
  <td style="text-align:center">{null_s}</td>
  <td style="font-size:.82rem;color:#444">{desc}</td>
</tr>"""

# ── Full HTML ────────────────────────────────────────────────────────────────
html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>About Data &#8211; Black Friday Romania</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,"Segoe UI",system-ui,sans-serif;background:#f0f2f5;color:#1f2328;font-size:13.5px;line-height:1.6}}
.wrap{{max-width:1060px;margin:0 auto;padding:28px 16px 60px}}

/* ── Hero ── */
.hero{{background:#1a3c5e;color:#fff;border-radius:10px;padding:30px 32px 26px;margin-bottom:24px}}
.hero h1{{font-size:1.75rem;font-weight:700;margin-bottom:6px;letter-spacing:-.3px}}
.hero p{{color:#a8d5ea;font-size:.92rem;max-width:680px;line-height:1.6}}
.hero .meta{{margin-top:14px;display:flex;gap:12px;flex-wrap:wrap}}
.hero .chip{{background:rgba(255,255,255,.13);border-radius:20px;padding:4px 13px;font-size:.8rem;color:#ddeeff}}

/* ── KPI strip ── */
.kpi-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;margin-bottom:26px}}
.kpi{{background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px 10px;text-align:center}}
.kpi .num{{font-size:1.75rem;font-weight:700;color:#1a3c5e}}
.kpi .sub{{font-size:.72rem;color:#57606a;margin-top:3px}}

/* ── Section wrapper ── */
.sec{{margin-bottom:34px}}
.sec-title{{font-size:1.05rem;font-weight:700;color:#1a3c5e;border-left:4px solid #e8622a;padding-left:9px;margin-bottom:10px}}
.sec-desc{{font-size:.85rem;color:#57606a;margin-bottom:14px;line-height:1.55}}

/* ── Legend key ── */
.legend-key{{display:flex;gap:18px;margin-bottom:14px;flex-wrap:wrap}}
.legend-item{{display:flex;align-items:center;gap:6px;font-size:.82rem;color:#444}}
.legend-dot{{width:11px;height:11px;border-radius:50%;flex-shrink:0}}

/* ── Data table wrapper ── */
.dt-outer{{border:1px solid #d0d7de;border-radius:8px;overflow:hidden;background:#fff}}

/* sticky header */
.dt-scroll{{overflow:auto;max-height:calc(7 * 38px + 42px);/* 7 data rows + header */}}
table.dt{{width:100%;border-collapse:collapse;font-size:.78rem;min-width:1200px}}
table.dt thead th{{
  position:sticky;top:0;z-index:2;
  padding:9px 10px;white-space:nowrap;
  font-weight:700;font-size:.77rem;
  border-bottom:2px solid #d0d7de;
  background:#f7f8fa;
  cursor:default;
  user-select:none;
}}
table.dt thead th .col-name{{display:block;margin-bottom:3px}}
table.dt thead th .col-badge{{
  display:inline-block;border-radius:4px;padding:1px 6px;
  font-size:.68rem;font-weight:600;color:#fff;letter-spacing:.3px
}}
table.dt tbody tr{{border-bottom:1px solid #eaecef}}
table.dt tbody tr:last-child{{border-bottom:none}}
table.dt tbody tr:nth-child(odd){{background:#fff}}
table.dt tbody tr:nth-child(even){{background:#f9fafb}}
table.dt tbody tr:hover{{background:#eef4fb}}
table.dt td{{padding:7px 10px;white-space:nowrap;max-width:260px;overflow:hidden;text-overflow:ellipsis;vertical-align:middle}}
/* column type colours on cells */
table.dt td.col-unique{{color:{COL_UNIQUE};font-weight:600}}
table.dt td.col-num{{color:{COL_NUM}}}
table.dt td.col-cat{{color:#333}}

/* null cell */
.cell-null{{color:#bbb;font-style:italic}}
/* bool cells */
.bool-t{{color:#2d9e6b;font-weight:700}}
.bool-f{{color:#aaa}}

/* scrollbar hint */
.scroll-hint{{text-align:right;font-size:.75rem;color:#aaa;margin-top:5px}}

/* ── Column legend table ── */
.tbl-wrap{{overflow-x:auto}}
table.leg{{width:100%;border-collapse:collapse;font-size:.82rem}}
table.leg th{{background:#1a3c5e;color:#fff;padding:7px 10px;text-align:left;font-size:.79rem;white-space:nowrap}}
table.leg td{{padding:6px 10px;border-bottom:1px solid #eaecef;vertical-align:top}}
table.leg tr:nth-child(even) td{{background:#f7f8fa}}
table.leg tr:hover td{{background:#eef4fb}}
.badge{{display:inline-block;border-radius:12px;padding:2px 9px;font-size:.73rem;font-weight:700;color:#fff}}

/* footer */
.footer{{text-align:center;font-size:.72rem;color:#bbb;border-top:1px solid #e5e7eb;padding-top:14px;margin-top:40px}}
</style>
</head>
<body>
<div class="wrap">

<!-- ═══════════════════ HERO ═══════════════════ -->
<div class="hero">
  <h1>&#128204; About This Data</h1>
  <p>
    This dataset captures <strong>Black Friday consumer behaviour trends in Romania</strong>
    from 2023 to 2026, compiled from the annual MKOR survey and NETOPIA Payments transaction data.
    It covers purchase intent, actual buying rates, shopping channels, product categories, budgets,
    discount expectations, information sources, barriers to purchase, satisfaction scores,
    and real-time payment activity &mdash; giving a 360° view of how Romanian shoppers
    plan, decide, and act around Black Friday each year.
  </p>
  <div class="meta">
    <span class="chip">&#128197; Years: {", ".join(str(y) for y in years)}</span>
    <span class="chip">&#128202; {n_rows} rows &times; {n_cols} columns</span>
    <span class="chip">&#127970; {n_themes} themes</span>
    <span class="chip">&#128269; Source: {" &amp; ".join(sources)}</span>
    <span class="chip">&#9989; {null_total} total missing values</span>
  </div>
</div>

<!-- ═══════════════════ KPIs ═══════════════════ -->
<div class="kpi-row">
  <div class="kpi"><div class="num">{n_rows}</div><div class="sub">Total rows</div></div>
  <div class="kpi"><div class="num">{n_cols}</div><div class="sub">Columns</div></div>
  <div class="kpi"><div class="num">{n_themes}</div><div class="sub">Unique themes</div></div>
  <div class="kpi"><div class="num">{df["metric"].nunique()}</div><div class="sub">Unique metrics</div></div>
  <div class="kpi"><div class="num">{df["segment"].nunique()}</div><div class="sub">Unique segments</div></div>
  <div class="kpi"><div class="num">{n_years}</div><div class="sub">Survey years</div></div>
  <div class="kpi"><div class="num">{df["base_n_missing"].sum()}</div><div class="sub">base_n flagged</div></div>
  <div class="kpi"><div class="num">{df["value_outlier_flag"].sum()}</div><div class="sub">Outlier flags</div></div>
</div>

<!-- ═══════════════════ DATA TABLE ═══════════════════ -->
<div class="sec">
  <div class="sec-title">Data Table</div>
  <div class="sec-desc">
    All <strong>{n_rows} rows</strong> are shown. The first 7 rows are visible; scroll down inside the table to see the rest.
    Scroll horizontally to see all {n_cols} columns. Hover a row to highlight it.
  </div>

  <!-- colour-type legend key -->
  <div class="legend-key">
    <div class="legend-item">
      <div class="legend-dot" style="background:{COL_UNIQUE}"></div>
      <span><strong style="color:{COL_UNIQUE}">Unique ID</strong> &mdash; one distinct value per row</span>
    </div>
    <div class="legend-item">
      <div class="legend-dot" style="background:{COL_NUM}"></div>
      <span><strong style="color:{COL_NUM}">Numerical</strong> &mdash; quantitative measurement</span>
    </div>
    <div class="legend-item">
      <div class="legend-dot" style="background:{COL_CAT}"></div>
      <span><strong style="color:{COL_CAT}">Categorical</strong> &mdash; label or grouping variable</span>
    </div>
  </div>

  <div class="dt-outer">
    <div class="dt-scroll" id="dtScroll">
      <table class="dt" id="mainTable">
        <thead id="thead"></thead>
        <tbody id="tbody"></tbody>
      </table>
    </div>
  </div>
  <div class="scroll-hint" id="scrollHint"></div>
</div>

<!-- ═══════════════════ COLUMN DESCRIPTIONS ═══════════════════ -->
<div class="sec">
  <div class="sec-title">Column Descriptions</div>
  <div class="sec-desc">
    One-line description of every column, its data type, number of unique values,
    and missing-value count. Column type is colour-coded to match the data table header.
  </div>
  <div class="tbl-wrap">
    <table class="leg">
      <thead>
        <tr>
          <th>Column</th>
          <th>Type</th>
          <th>dtype</th>
          <th style="text-align:center">Unique</th>
          <th style="text-align:center">Nulls</th>
          <th>Description</th>
        </tr>
      </thead>
      <tbody>
        {legend_rows}
      </tbody>
    </table>
  </div>
</div>

<div class="footer">Black Friday Trends in Romania &mdash; About Data &nbsp;|&nbsp; Made with IBM Bob</div>
</div>

<script>
const DATA      = {rows_json};
const COL_TYPES = {col_types_json};
const COLS      = {cols_json};

const BADGE_COLORS = {{
  unique: "{COL_UNIQUE}",
  num:    "{COL_NUM}",
  cat:    "{COL_CAT}"
}};
const BADGE_LABELS = {{
  unique: "ID",
  num:    "NUM",
  cat:    "CAT"
}};

// ── build header ──
const thead = document.getElementById("thead");
const hrow  = document.createElement("tr");
COLS.forEach(col => {{
  const th    = document.createElement("th");
  const ctype = COL_TYPES[col] || "cat";
  th.innerHTML = `
    <span class="col-name">${{col}}</span>
    <span class="col-badge" style="background:${{BADGE_COLORS[ctype]}}">${{BADGE_LABELS[ctype]}}</span>
  `;
  th.title = col;
  hrow.appendChild(th);
}});
thead.appendChild(hrow);

// ── build rows ──
const tbody = document.getElementById("tbody");
DATA.forEach(row => {{
  const tr = document.createElement("tr");
  COLS.forEach(col => {{
    const td    = document.createElement("td");
    const ctype = COL_TYPES[col] || "cat";
    const val   = row[col];

    if (val === null || val === undefined) {{
      td.innerHTML = '<span class="cell-null">null</span>';
    }} else if (typeof val === "boolean") {{
      td.innerHTML = val
        ? '<span class="bool-t">True</span>'
        : '<span class="bool-f">False</span>';
    }} else {{
      td.textContent = val;
    }}

    td.classList.add("col-" + ctype);
    td.title = val !== null && val !== undefined ? String(val) : "null";
    tr.appendChild(td);
  }});
  tbody.appendChild(tr);
}});

// ── scroll hint ──
const scroll = document.getElementById("dtScroll");
const hint   = document.getElementById("scrollHint");
function updateHint() {{
  const visible  = Math.round(scroll.scrollTop / 38);
  const total    = DATA.length;
  hint.textContent = `Showing rows ${{visible + 1}}–${{Math.min(visible + 7, total)}} of ${{total}}  ·  scroll to see more`;
}}
scroll.addEventListener("scroll", updateHint);
updateHint();
</script>
</body>
</html>"""

out_path = r"c:\IBM\about_data.html"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Written: {out_path}  ({len(html):,} chars)")
