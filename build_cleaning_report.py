import json

with open(r"c:\IBM\_rows.json", encoding="utf-8") as f:
    rows = json.load(f)

log_rows     = rows["log_rows"]
dtype_rows   = rows["dtype_rows"]
null_rows    = rows["null_rows"]
range_rows   = rows["range_rows"]
out_rows     = rows["out_rows"]
profile_rows = rows["profile_rows"]

css = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,"Segoe UI",system-ui,sans-serif;background:#f0f2f5;color:#1f2328;font-size:13px;line-height:1.55}
.wrap{max-width:1000px;margin:0 auto;padding:24px 16px 60px}
.hero{background:#1a3c5e;color:#fff;border-radius:10px;padding:30px 28px 24px;margin-bottom:24px}
.hero h1{font-size:1.6rem;font-weight:700;margin-bottom:5px}
.hero p{color:#a8d5ea;font-size:.88rem}
.hero .meta{margin-top:12px;display:flex;gap:14px;flex-wrap:wrap}
.hero .badge{background:rgba(255,255,255,.12);border-radius:20px;padding:4px 12px;font-size:.78rem;color:#e0eef8}
.kpi-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-bottom:24px}
.kpi{background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:14px 10px;text-align:center}
.kpi .num{font-size:1.7rem;font-weight:700;color:#1a3c5e}
.kpi .sub{font-size:.72rem;color:#57606a;margin-top:3px}
.sec{margin-bottom:32px}
.sec-title{font-size:1rem;font-weight:700;color:#1a3c5e;border-left:4px solid #e8622a;padding-left:9px;margin-bottom:12px}
.sec-desc{font-size:.83rem;color:#57606a;margin-bottom:10px;line-height:1.5}
.tbl-wrap{overflow-x:auto;margin-bottom:4px}
table{width:100%;border-collapse:collapse;font-size:.82rem}
th{background:#1a3c5e;color:#fff;text-align:left;padding:7px 9px;white-space:nowrap;font-size:.8rem}
td{padding:5px 9px;border-bottom:1px solid #e5e7eb;vertical-align:top}
tr:nth-child(even) td{background:#f7f8fa}
tr.grp-row td{padding:5px 9px !important}
tr.rationale-row td{background:#fffbf5 !important;border-bottom:2px solid #e5e7eb}
.rationale{font-size:.78rem;color:#7a5c1e;font-style:italic;padding:4px 9px 6px}
tr.changed td{background:#f0fff4 !important}
tr.new-col td{background:#f5f0ff !important}
code{background:#f0f2f5;border-radius:3px;padding:1px 4px;font-size:.8rem;font-family:monospace}
.badge-rows{background:#e8622a;color:#fff;border-radius:10px;padding:1px 7px;font-size:.75rem;font-weight:700}
.badge-zero{background:#e5e7eb;color:#aaa;border-radius:10px;padding:1px 7px;font-size:.75rem}
.badge-extreme{background:#e8622a;color:#fff;border-radius:10px;padding:2px 8px;font-size:.75rem;font-weight:700;white-space:nowrap}
.insight{background:#fff8f0;border-left:4px solid #e8622a;border-radius:4px;padding:10px 12px;margin-bottom:12px;font-size:.84rem}
.insight strong{color:#e8622a}
.pass{color:#2d9e6b;font-weight:700}
.fail{color:#c0392b;font-weight:700}
.footer{text-align:center;font-size:.72rem;color:#aaa;border-top:1px solid #e5e7eb;padding-top:14px;margin-top:40px}
"""

parts = []
parts.append("<!DOCTYPE html>")
parts.append('<html lang="en"><head><meta charset="UTF-8">')
parts.append('<meta name="viewport" content="width=device-width,initial-scale=1">')
parts.append("<title>Data Cleaning Report &#8211; Black Friday Romania</title>")
parts.append(f"<style>{css}</style></head><body>")
parts.append('<div class="wrap">')

# HERO
parts.append("""
<div class="hero">
  <h1>&#128269; Data Cleaning Report</h1>
  <p>Black Friday Trends in Romania &mdash; Full pipeline: type coercion, missing-value strategy,
     deduplication, text standardisation, range checks, outlier analysis &amp; memory optimisation</p>
  <div class="meta">
    <span class="badge">&#128197; Data: 2023&ndash;2026</span>
    <span class="badge">&#128202; 185 rows &rarr; 185 rows (0 dropped)</span>
    <span class="badge">&#128274; 11 cols &rarr; 13 cols (+2 flag cols)</span>
    <span class="badge">&#9881; 30 cleaning steps</span>
    <span class="badge">&#128190; 34% memory saved</span>
  </div>
</div>
""")

# KPIs
parts.append("""
<div class="kpi-row">
  <div class="kpi"><div class="num">0</div><div class="sub">Rows dropped</div></div>
  <div class="kpi"><div class="num">0</div><div class="sub">Exact duplicates</div></div>
  <div class="kpi"><div class="num">0</div><div class="sub">Range violations</div></div>
  <div class="kpi"><div class="num">2</div><div class="sub">Outliers (kept+flagged)</div></div>
  <div class="kpi"><div class="num">28</div><div class="sub">Notes filled</div></div>
  <div class="kpi"><div class="num">16</div><div class="sub">base_n flagged</div></div>
  <div class="kpi"><div class="num">34%</div><div class="sub">Memory saved</div></div>
  <div class="kpi"><div class="num">30</div><div class="sub">Cleaning steps</div></div>
</div>
""")

# EXECUTIVE SUMMARY
parts.append("""
<div class="sec">
  <div class="sec-title">Executive Summary</div>
  <div class="insight"><strong>Dataset quality:</strong> The raw file is well-structured. No exact or near-duplicates exist.
  No value lies outside its valid domain range. 0 rows were deleted &mdash; every issue was resolved in-place.</div>
  <div class="insight"><strong>Key fixes applied:</strong>
    (1) All numeric columns were loaded as text and coerced to correct <code>int</code>/<code>float</code> types.
    (2) Python <code>nan</code> strings left by <code>dtype=str</code> load were reverted to real NaN.
    (3) NETOPIA/MKOR acronym casing was restored after Title-Case normalisation.
    (4) <code>unit</code> value <em>&ldquo;hour of day (11:00)&rdquo;</em> had a data value embedded in the label &mdash; separated.
    (5) 16 missing <code>base_n</code> values are legitimate (NETOPIA aggregates) &mdash; flagged, not filled.
    (6) 28 missing <code>note</code> values filled with &ldquo;&mdash;&rdquo; (display sentinel).</div>
  <div class="insight"><strong>Dataset-specific rules (P22):</strong>
    <code>Product_Category_2/3 &rarr; 0</code> and <code>4+ &rarr; 4</code> are documented and guarded in the pipeline.
    Neither pattern exists in this dataset but the code handles them for future loads.</div>
  <div class="insight"><strong>Outliers:</strong> Two statistical outliers detected by IQR &mdash; both are correct published
    values from NETOPIA Payments, classified as <em>REAL BUT EXTREME</em>. Kept and flagged via
    <code>value_outlier_flag</code> column.</div>
</div>
""")

# PROFILE
parts.append(f"""
<div class="sec">
  <div class="sec-title">1. Before vs After Column Profile</div>
  <div class="sec-desc">&#129001; Green highlight = row changed during cleaning. &#128995; Purple = new column added.
  Coloured dtype/null = value changed.</div>
  <div class="tbl-wrap">
    <table>
      <tr>
        <th>Column</th>
        <th>dtype Before</th>
        <th>dtype After</th>
        <th>Nulls Before</th>
        <th>Nulls After</th>
        <th>Range / Top Values (Before)</th>
      </tr>
      {profile_rows}
    </table>
  </div>
</div>
""")

# DTYPE
parts.append(f"""
<div class="sec">
  <div class="sec-title">2. Data Type Coercions</div>
  <div class="sec-desc">All columns were intentionally loaded as <code>str</code> to surface hidden type issues,
  then explicitly cast to their correct types.</div>
  <div class="tbl-wrap">
    <table>
      <tr><th>Column</th><th>Before</th><th>After</th><th>Changed?</th></tr>
      {dtype_rows}
    </table>
  </div>
</div>
""")

# NULLS
parts.append(f"""
<div class="sec">
  <div class="sec-title">3. Missing Value Strategy (Per Column, With Rationale)</div>
  <div class="sec-desc">Each column received an individual fill/keep/flag decision. No column uses a blanket
  approach &mdash; every choice is justified by domain knowledge.</div>
  <div class="tbl-wrap">
    <table>
      <tr>
        <th>Column</th>
        <th>Nulls Before</th>
        <th>Nulls After</th>
        <th>Status</th>
        <th>Decision &amp; Rationale</th>
      </tr>
      {null_rows}
    </table>
  </div>
</div>
""")

# RANGE
parts.append(f"""
<div class="sec">
  <div class="sec-title">4. Valid Range Checks</div>
  <div class="sec-desc">Each unit type has domain-specific valid bounds. Applied per unit group, not globally.
  Violations would be fixed (data-entry error) or dropped (unrecoverable).</div>
  <div class="tbl-wrap">
    <table>
      <tr><th>Unit</th><th>Valid Rule</th><th>Violations Found</th><th>Result</th></tr>
      {range_rows}
    </table>
  </div>
</div>
""")

# OUTLIERS
parts.append(f"""
<div class="sec">
  <div class="sec-title">5. Outlier Analysis</div>
  <div class="sec-desc">IQR method applied <strong>per unit group</strong> &mdash; not globally (mixing RON with percentages
  would produce meaningless fences). Two outliers detected.</div>
  <div class="tbl-wrap">
    <table>
      <tr>
        <th>Row</th><th>Unit</th><th>Value</th><th>Segment</th>
        <th>Detection</th><th>Class</th><th>Decision</th><th>Rationale</th>
      </tr>
      {out_rows}
    </table>
  </div>
  <div class="insight" style="margin-top:10px">
    <strong>Why KEEP and not DROP?</strong> These are confirmed published values from NETOPIA Payments &mdash;
    a reputable payment processor. Dropping them would destroy valid business intelligence.
    The <code>value_outlier_flag</code> column lets analysts filter them in or out without irreversible data loss.
  </div>
</div>
""")

# DUPLICATES
parts.append("""
<div class="sec">
  <div class="sec-title">6. Duplicate Detection</div>
  <div class="tbl-wrap">
    <table>
      <tr><th>Check Type</th><th>Key Columns</th><th>Duplicates Found</th><th>Action</th></tr>
      <tr>
        <td>Exact row duplicates</td>
        <td>All 11 original columns</td>
        <td><span class="pass">0</span></td>
        <td>None needed &mdash; dataset was deduplicated at source</td>
      </tr>
      <tr>
        <td>Near-duplicates</td>
        <td><code>theme, metric, segment, year</code></td>
        <td><span class="pass">0</span></td>
        <td>None needed &mdash; each composite key is unique (correctly tidy long format)</td>
      </tr>
    </table>
  </div>
</div>
""")

# DATASET-SPECIFIC
parts.append("""
<div class="sec">
  <div class="sec-title">7. Dataset-Specific Fixes (P22 Requirements)</div>
  <div class="tbl-wrap">
    <table>
      <tr><th>Rule</th><th>Present in Dataset?</th><th>Rows</th><th>Fix</th><th>Rationale</th></tr>
      <tr>
        <td><code>Product_Category_2/3</code> missing &rarr; <code>0</code></td>
        <td>No &mdash; columns absent from MKOR survey data</td>
        <td>0</td>
        <td>Documented &amp; guarded for future loads</td>
        <td>Missing secondary category means single-category product. <code>0</code> is the conventional sentinel
            (not a real category code). Used in Kaggle BF Sales dataset, not here.</td>
      </tr>
      <tr>
        <td><code>"4+" years</code> &rarr; <code>4</code></td>
        <td>No &mdash; pattern absent</td>
        <td>0</td>
        <td>Guard regex on <code>segment</code> &amp; <code>metric</code></td>
        <td>Ordinal text like &ldquo;4+&rdquo; cannot be used in numeric analysis.
            Pipeline strips <code>+</code> suffix automatically on future loads.</td>
      </tr>
    </table>
  </div>
</div>
""")

# MEMORY
parts.append("""
<div class="sec">
  <div class="sec-title">8. Memory Optimisation (category dtype)</div>
  <div class="tbl-wrap">
    <table>
      <tr><th>Column</th><th>Before</th><th>After</th><th>Unique Values</th><th>Principle</th></tr>
      <tr class="changed">
        <td><code>theme</code></td><td><code>object</code></td><td><code>category</code></td>
        <td>12</td><td>Integer codes + lookup; ~50 bytes/cell &rarr; ~1 byte/cell</td>
      </tr>
      <tr class="changed">
        <td><code>unit</code></td><td><code>object</code></td><td><code>category</code></td>
        <td>10</td><td>Same principle; 10 unique across 185 rows</td>
      </tr>
      <tr class="changed">
        <td><code>source</code></td><td><code>object</code></td><td><code>category</code></td>
        <td>3</td><td>Only 3 unique sources &mdash; highest ratio savings</td>
      </tr>
      <tr>
        <td colspan="4" style="font-weight:700;color:#1a3c5e">Total: 92,721 B &rarr; 61,161 B</td>
        <td style="color:#2d9e6b;font-weight:700">&#9660; 34.0% reduction</td>
      </tr>
    </table>
  </div>
  <div class="insight">
    <strong>Why this matters:</strong> When loaded repeatedly in Jupyter, joined to larger DataFrames,
    or scaled up with more years, <code>category</code> dtype avoids redundant string storage.
    GroupBy and filter operations on category columns are also faster.
  </div>
</div>
""")

# FULL LOG
parts.append(f"""
<div class="sec">
  <div class="sec-title">9. Full Cleaning Log (30 Steps)</div>
  <div class="sec-desc">Every problem detected, fix applied, rows affected, and decision rationale.
  Colour-coded by cleaning phase.</div>
  <div class="tbl-wrap">
    <table>
      <tr><th>Step</th><th>Problem Detected</th><th>Fix Applied</th><th>Rows</th></tr>
      {log_rows}
    </table>
  </div>
</div>
""")

# OUTPUT FILES
parts.append("""
<div class="sec">
  <div class="sec-title">10. Output Files</div>
  <div class="tbl-wrap">
    <table>
      <tr><th>File</th><th>Description</th></tr>
      <tr><td><code>Black_Friday_Trends_in_Romania_clean.csv</code></td>
          <td>Cleaned dataset (185 rows &times; 13 columns). Ready for analysis.</td></tr>
      <tr><td><code>cleaning_log.json</code></td>
          <td>Machine-readable log: 30 entries each with step, problem, fix, rows_affected, decision_rationale.</td></tr>
      <tr><td><code>profile_comparison.json</code></td>
          <td>Column-level before/after profile: dtype, nulls, min/max/mean, top values.</td></tr>
      <tr><td><code>clean.py</code></td>
          <td>Fully reproducible Python cleaning pipeline. Re-run on any update to the raw CSV.</td></tr>
      <tr><td><code>cleaning_report.html</code></td>
          <td>This report &mdash; complete before/after view for stakeholders.</td></tr>
    </table>
  </div>
</div>
""")

parts.append("""
<div class="footer">
  Black Friday Trends in Romania &mdash; Data Cleaning Report &nbsp;|&nbsp;
  Python 3.15 &middot; pandas &middot; numpy &nbsp;|&nbsp; Made with IBM Bob
</div>
</div></body></html>
""")

html = "\n".join(parts)

with open(r"c:\IBM\cleaning_report.html", "w", encoding="utf-8") as f:
    f.write(html)

print(f"Report written: {len(html):,} chars")
