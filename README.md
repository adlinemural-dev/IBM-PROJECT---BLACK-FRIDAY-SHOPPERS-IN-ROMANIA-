# Black Friday Shoppers in Romania — Data Analysis

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![HTML](https://img.shields.io/badge/Report-HTML%20%2B%20SVG-E34F26?logo=html5&logoColor=white)
![Kaggle](https://img.shields.io/badge/Dataset-Kaggle-20BEFF?logo=kaggle&logoColor=white)

**Student:** Adline Mural Rodrigues | Reg. No. 26250105 | MCA 1st Year
**Institution:** St. Aloysius (Deemed to be University), AIMIT Center

---

## 📋 Project Description

This project analyses Romanian consumer behaviour during Black Friday using the
[Planned or Impulsive? Black Friday in Romania](https://www.kaggle.com/datasets/romaniandatatribe/planned-or-impulsive-black-friday-in-romania)
dataset published on Kaggle by Romanian Data Tribe. The dataset spans 2023–2026 across
12 behavioural and demographic themes (185 rows × 11 columns, long/tidy format) and captures
metrics such as buyer intent, category preferences, budget allocation, channel choice, and
payment-processor transaction patterns. The central question answered is: *are Romanian Black
Friday shoppers becoming more planned and deliberate over time, or does impulsive buying still
dominate?* All analysis is performed in Python using pandas and scipy, and the results are
published as a single self-contained dark-theme HTML report (`report_unified.html`) with
inline SVG charts — no external dependencies required to view it.

---

## 🔑 Key Findings

- **Buyer intent is rising sharply.** The share of respondents who planned their Black Friday
  purchases in advance grew from **57% (2023) to 70% (2026)** — a +13 percentage-point gain
  with a linear-regression fit of R² = 0.857, confirming a strong upward trend.
- **Home Appliances & Electronics dominates category preference**, chosen by **51%** of
  shoppers, making it by far the most popular Black Friday segment in Romania.
- **Budgets and planning horizons are substantial.** The average declared budget is
  **2,100 RON**, with shoppers beginning to plan an average of **4.1 weeks** before the event.
- **Online shopping rebounded to 60% in 2026** after a mid-period dip, reinforcing e-commerce
  as the primary Black Friday channel for Romanian consumers.
- **Black Friday is spreading beyond a single day.** The NETOPIA BF-day transaction
  multiplier fell from **1.9× (2023) to 1.4× (2026)**, indicating that spending is
  distributing across the entire Black Friday week rather than spiking on one day.

---

## 🗂️ Project Structure

```
.
├── Black_Friday_Trends_in_Romania.csv       # Raw dataset (Kaggle source)
├── Black_Friday_Trends_in_Romania_clean.csv # Cleaned dataset (185 rows × 13 cols)
├── clean.py                                 # 30-step data cleaning pipeline
├── gen_payload.py                           # Generates all_data.json
├── gen_stats.py                             # Generates stats_data.json
├── gen_viz.py                               # Generates viz_data.json
├── gen_unified_report.py                    # Builds the main HTML report
├── gen_insights_clean.py                    # Adds the Insights section to the report
└── report_unified.html                      # ★ Final report — open in any browser
```

| File | Purpose |
|---|---|
| `Black_Friday_Trends_in_Romania.csv` | Raw dataset as downloaded from Kaggle |
| `Black_Friday_Trends_in_Romania_clean.csv` | Cleaned and augmented dataset (185 × 13) |
| `clean.py` | 30-step cleaning pipeline: type coercion, deduplication, outlier flagging, derived columns |
| `gen_payload.py` | Serialises the cleaned data to `all_data.json` for use by report generators |
| `gen_stats.py` | Runs all statistical tests and writes results to `stats_data.json` |
| `gen_viz.py` | Computes aggregations and SVG chart data, writes `viz_data.json` |
| `gen_unified_report.py` | Assembles all JSON payloads into the unified HTML report |
| `gen_insights_clean.py` | Appends the narrative Insights section to `report_unified.html` |
| `report_unified.html` | **Final deliverable** — fully self-contained, no internet required |

---

## ▶️ How to Run

**Step 1 — Install dependencies**

```bash
pip install pandas scipy
```

> No additional packages are needed. Chart output is inline SVG; `matplotlib` is not used.

**Step 2 — Run the generator scripts in order**

```bash
python clean.py
python gen_payload.py
python gen_stats.py
python gen_viz.py
python gen_unified_report.py
python gen_insights_clean.py
```

Each script reads the output of the previous step. Run them strictly in the order shown above.

**Step 3 — Open the report**

```bash
# Windows
start report_unified.html

# macOS
open report_unified.html

# Linux
xdg-open report_unified.html
```

The file is fully self-contained — all styles, data, and SVG charts are embedded inline.

---

## 📊 Report Sections

The final `report_unified.html` contains seven sections:

| # | Section | Contents |
|---|---|---|
| 1 | **About Data** | Dataset overview, schema, year/theme coverage, source metadata |
| 2 | **Cleaning** | 30-step pipeline log, before/after row counts, derived columns added |
| 3 | **Distribution** | Frequency tables and SVG bar/pie charts for all categorical variables |
| 4 | **Correlation** | Pearson, Spearman, and Cramér's V heatmaps across numeric and categorical pairs |
| 5 | **Statistics** | Hypothesis test results (t-test, ANOVA, permutation, bootstrap CI) with p-values |
| 6 | **Visualisation** | Year-on-year trend lines (buyer intent, budget, channel share, BF-day multiplier) |
| 7 | **Insights** | Narrative interpretation of all findings with supporting statistics |

---

## 🧮 Statistical Methods Used

| Method | Applied To |
|---|---|
| Pearson correlation | Linear relationships between numeric variables |
| Spearman correlation | Monotonic relationships / ordinal variables |
| Cramér's V | Association strength between categorical variable pairs |
| D'Agostino normality test | Checking distributional assumptions before parametric tests |
| Independent-samples t-test | Comparing means between two groups |
| One-way ANOVA | Comparing means across three or more groups |
| Permutation test | Non-parametric significance testing without distributional assumptions |
| Bootstrap confidence intervals | Robust CI estimation for small samples |
| Linear regression (OLS) | Year-on-year trend fitting (e.g., buyer intent R² = 0.857) |

---

## 📄 License

This project is released under the [MIT License](LICENSE).

---

## 🙏 Acknowledgements

- **MKOR Consulting & Research** — for designing and conducting the original Black Friday
  consumer surveys in Romania.
- **NETOPIA Payments** — for providing transaction-level Black Friday payment data used in
  the BF-day multiplier analysis.
- **Kaggle / Romanian Data Tribe** — for publishing and maintaining the dataset at
  [kaggle.com/datasets/romaniandatatribe/planned-or-impulsive-black-friday-in-romania](https://www.kaggle.com/datasets/romaniandatatribe/planned-or-impulsive-black-friday-in-romania).
