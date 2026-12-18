
import json, html as html_mod

with open(r"c:\IBM\cleaning_log.json", encoding="utf-8") as f:
    log = json.load(f)
with open(r"c:\IBM\profile_comparison.json", encoding="utf-8") as f:
    cmp = json.load(f)

before = cmp["before"]
after  = cmp["after"]
delta  = cmp["delta"]

step_groups = {
    "1": ("Data Type Coercion",     "#1a3c5e"),
    "2": ("Text Standardisation",   "#2d6a9f"),
    "3": ("Missing Values",         "#c0392b"),
    "4": ("Duplicate Detection",    "#2d9e6b"),
    "5": ("Valid Range Checks",     "#7c5cd8"),
    "6": ("Outlier Analysis",       "#e8622a"),
    "7": ("Dataset-Specific Fixes", "#8e44ad"),
    "8": ("Memory Optimisation",    "#57606a"),
}

log_rows = ""
prev_group = None
for entry in log:
    grp = entry["step"][0]
    gname, gcol = step_groups.get(grp, ("Other","#444"))
    if grp != prev_group:
        log_rows += f'<tr class="grp-row"><td colspan="4" style="background:{gcol};color:#fff;font-weight:700;padding:6px 10px">Step {grp} — {gname}</td></tr>'
        prev_group = grp
    rows = entry["rows_affected"]
    badge = f'<span class="badge-rows">{rows}</span>' if rows > 0 else '<span class="badge-zero">0</span>'
    prob = html_mod.escape(entry["problem"])
    fix  = html_mod.escape(entry["fix"])
    rat  = html_mod.escape(entry["decision_rationale"])
    log_rows += f"""
<tr>
  <td style="color:{gcol};font-weight:600">{entry["step"]}</td>
  <td>{prob}</td>
  <td>{fix}</td>
  <td style="text-align:center">{badge}</td>
</tr>
<tr class="rationale-row">
  <td></td>
  <td colspan="3" class="rationale">&#128161; {rat}</td>
</tr>"""

dtype_rows = ""
for col, d in delta.items():
    changed = d["dtype_changed"]
    chg_class = "changed" if changed else ""
    icon = "&#10004;" if changed else "&mdash;"
    dtype_rows += f"""<tr class="{chg_class}">
  <td><code>{col}</code></td>
  <td><code>{d["dtype_before"]}</code></td>
  <td><code>{d["dtype_after"]}</code></td>
  <td style="text-align:center;color:{'#2d9e6b' if changed else '#aaa'}">{icon}</td>
</tr>"""

null_rows = ""
all_cols_null = {col: delta.get(col, {"nulls_before":0,"nulls_after":0,"null_delta":0})
                 for col in before["columns"]}
decisions = {
    "base_n": "KEEP as NaN + FLAG &mdash; NETOPIA rows have no survey N by design",
    "note":   "FILL &lsquo;&mdash;&rsquo; &mdash; optional annotation; missing = no note exists",
}
for col, d in all_cols_null.items():
    nb, na, nd = d["nulls_before"], d["nulls_after"], d["null_delta"]
    pct_b = before["columns"][col]["pct_null"]
    pct_a = after["columns"].get(col, {}).get("pct_null", pct_b)
    if nb == 0 and na == 0:
        status = '<span style="color:#aaa">None</span>'
    elif nd < 0:
        status = f'<span style="color:#2d9e6b">&#9660; {nd} fixed</span>'
    elif nd > 0:
        status = f'<span style="color:#c0392b">&#9650; +{nd}</span>'
    else:
        status = f'<span style="color:#e8622a">Retained ({na})</span>'
    dec = decisions.get(col, "No nulls &mdash; no action")
    null_rows += f"""<tr>
  <td><code>{col}</code></td>
  <td style="text-align:center">{nb} ({pct_b}%)</td>
  <td style="text-align:center">{na} ({pct_a}%)</td>
  <td>{status}</td>
  <td style="font-size:.8rem;color:#57606a">{dec}</td>
</tr>"""

range_checks = [
    ("%", "0 &ndash; 100", "0", "PASS"),
    ("% of price", "0 &ndash; 100", "0", "PASS"),
    ("RON", "&gt; 0", "0", "PASS"),
    ("weeks", "(0, 52]", "0", "PASS"),
    ("score (max 7)", "1 &ndash; 7", "0", "PASS"),
    ("x (multiplier)", "&gt; 0", "0", "PASS"),
    ("year", "{2023,2024,2025,2026}", "0", "PASS"),
    ("slide", "&ge; 1", "0", "PASS"),
]
range_rows = ""
for unit, rule, viol, result in range_checks:
    color = "#2d9e6b" if result == "PASS" else "#c0392b"
    range_rows += f"""<tr>
  <td><code>{unit}</code></td>
  <td>{rule}</td>
  <td style="text-align:center">{viol}</td>
  <td style="color:{color};font-weight:700">{result}</td>
</tr>"""

outlier_data = [
    (179, "% change", "8.0", "Active merchants", "IQR (small group of 3)", "REAL EXTREME", "KEEP + FLAG",
     "Legitimate NETOPIA data point; lowest % change in a 3-row group inflates IQR sensitivity"),
    (182, "RON", "400.0", "NETOPIA avg transaction value", "IQR", "REAL EXTREME", "KEEP + FLAG",
     "400 RON BF-day avg is +60% vs annual avg &mdash; correct published figure, not a data error"),
]
out_rows = ""
for rid, unit, val, seg, method, clas, decision, reason in outlier_data:
    out_rows += f"""<tr>
  <td style="text-align:center">{rid}</td>
  <td><code>{unit}</code></td>
  <td style="text-align:center;font-weight:700">{val}</td>
  <td style="font-size:.82rem">{seg}</td>
  <td>{method}</td>
  <td><span class="badge-extreme">{clas}</span></td>
  <td><span style="color:#2d9e6b;font-weight:700">{decision}</span></td>
  <td style="font-size:.8rem;color:#57606a">{reason}</td>
</tr>"""

profile_rows = ""
for col in before["columns"]:
    bc = before["columns"][col]
    ac = after["columns"].get(col, bc)
    dtype_changed = bc["dtype"] != ac["dtype"]
    null_changed  = bc["nulls"] != ac["nulls"]
    row_class = "changed" if (dtype_changed or null_changed) else ""
    b_dtype = f'<code>{bc["dtype"]}</code>'
    a_dtype = f'<code style="color:#2d9e6b;font-weight:700">{ac["dtype"]}</code>' if dtype_changed else f'<code>{ac["dtype"]}</code>'
    b_null = str(bc["nulls"])
    a_null = f'<span style="color:#2d9e6b;font-weight:700">{ac["nulls"]}</span>' if null_changed else str(ac["nulls"])
    if "mean" in bc and bc["mean"] is not None:
        b_range = f'{bc["min"]} &ndash; {bc["max"]} (&mu;={bc["mean"]})'
        a_range = f'{ac.get("min",bc["min"])} &ndash; {ac.get("max",bc["max"])} (&mu;={ac.get("mean",bc["mean"])})'
    else:
        top = list(bc.get("top5",{}).keys())[:2]
        b_range = ", ".join(html_mod.escape(str(t)) for t in top) if top else "&mdash;"
        a_range = b_range
    profile_rows += f"""<tr class="{row_class}">
  <td><code>{col}</code></td>
  <td>{b_dtype}</td>
  <td>{a_dtype}</td>
  <td style="text-align:center">{b_null}</td>
  <td style="text-align:center">{a_null}</td>
  <td style="font-size:.78rem;color:#57606a">{b_range[:80]}</td>
</tr>"""

for col in cmp["new_columns_added"]:
    if col in after["columns"]:
        ac = after["columns"][col]
        profile_rows += f"""<tr class="new-col">
  <td><code>{col} &#10024;</code></td>
  <td><span style="color:#aaa">&mdash;</span></td>
  <td><code style="color:#8e44ad">{ac["dtype"]}</code></td>
  <td style="text-align:center;color:#aaa">&mdash;</td>
  <td style="text-align:center">{ac["nulls"]}</td>
  <td style="font-size:.78rem;color:#57606a">New column added during cleaning</td>
</tr>"""

with open(r"c:\IBM\_rows.json", "w", encoding="utf-8") as f:
    json.dump({
        "log_rows": log_rows,
        "dtype_rows": dtype_rows,
        "null_rows": null_rows,
        "range_rows": range_rows,
        "out_rows": out_rows,
        "profile_rows": profile_rows
    }, f, ensure_ascii=False)
print("Done. _rows.json saved.")
