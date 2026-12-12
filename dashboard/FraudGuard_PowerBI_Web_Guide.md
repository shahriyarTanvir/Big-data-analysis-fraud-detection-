# FraudGuard — Power BI Service (Web) Implementation, Validation & Demo Guide

> **Scope & Status Note:** This guide pairs with the generated Power BI Service deliverables in `dashboard/`:
> - [FraudGuard_PowerBI_Data.xlsx](FraudGuard_PowerBI_Data.xlsx) — single self-contained Excel workbook with 6 named Excel tables (`Transactions`, `Calendar`, `ModelMetrics`, `PRCurveData`, `ROCCurveData`, `ValidationCostCurve`).
> - [FraudGuard_Theme.json](FraudGuard_Theme.json) — custom 16:9 enterprise banking color theme (`#142638`, `#101827`, `#087F8C`, `#F3F6FA`, `#FFFFFF`, `#16A34A`, `#D97706`, `#DC2626`, `#1E293B`, `#64748B`).
> - [FraudGuard_DAX_Measures.dax](FraudGuard_DAX_Measures.dax) — complete validated DAX measures using `DIVIDE()` and actual column names.
>
> **Important Honest Disclosure:** No browser remote-debugging session (`chrome://inspect/#remote-debugging`) or Power BI REST API credentials were accessible from this environment, so the online Power BI Service workspace (`https://app.powerbi.com`) has **not** yet been modified remotely. Everything below has been pre-computed and verified locally from the project's actual datasets and saved models (`models/*.joblib`), with **zero** fabricated numbers and **no** retraining of existing ML models.

---

## 1. Exact Minimum Manual Steps in Power BI Service (`https://app.powerbi.com`)

> **Free Account Compatible:** Use **My workspace** (does not require Power BI Pro/Premium, paid capacity, or Power BI Desktop).

### Step A — Upload Workbook & Create Semantic Model (`FraudGuard Semantic Model`)
1. Open [https://app.powerbi.com](https://app.powerbi.com) and sign in.
2. Open **My workspace** in the left navigation bar.
3. Click **Upload** → **Browse** → select `dashboard/FraudGuard_PowerBI_Data.xlsx`.
   *(If your tenant prompts to "Import" vs "Connect", choose **Import Excel data into Power BI** so a native semantic model is created, or **New** → **Semantic model** → **Excel** → upload `FraudGuard_PowerBI_Data.xlsx` and select all 6 tables: `Transactions`, `Calendar`, `ModelMetrics`, `PRCurveData`, `ROCCurveData`, `ValidationCostCurve`.)*
4. Rename the resulting semantic model to **`FraudGuard Semantic Model`** (ellipsis `...` → **Settings** or header rename).

### Step B — Configure Data Types, Relationships & Sorting (Web Model View)
1. Open **FraudGuard Semantic Model** → click **Open data model** (switch to **Editing** mode if prompted; note: in Power BI Service Free, if *Open data model* is disabled in workspace settings, enable *Users can edit data models in the Power BI service (preview)* or use the **Create report** + **New measure** toolbar where supported).
2. Verify column data types:
   - `Transactions[trans_num]`, `card_id`, `category`, `state`, `risk_band`, `risk_level`, `outcome`, `amount_band`, `score_band`, `day_of_week`: **Text**
   - `Transactions[timestamp]`: **Date/Time**
   - `Transactions[transaction_date]`, `Calendar[Date]`: **Date**
   - `Transactions[amount]`, `fraud_score`, `estimated_cost`: **Decimal Number**
   - `Transactions[actual_fraud]`, `predicted_fraud`, `hour_of_day`, `day_of_week_num`, `amount_band_sort`, `score_band_sort`, `risk_level_sort`: **Whole Number**
   - `ModelMetrics[model]`, `split`, `mode`, `selection_role`: **Text**; `tn`, `fp`, `fn`, `tp`: **Whole Number**; all rates/scores/thresholds/`cost`: **Decimal Number**
3. **Configure Sort By Column** (prevents alphabetical mis-sorting):
   - `Transactions[risk_level]` → Sort by `risk_level_sort` (`Critical`, `High`, `Moderate`, `Low`)
   - `Transactions[amount_band]` → Sort by `amount_band_sort` (`< 25`, `25 - 75`, `75 - 150`, `150 - 500`, `500+`)
   - `Transactions[score_band]` → Sort by `score_band_sort` (`0.0 - 0.1` ... `0.9 - 1.0`)
   - `Transactions[day_of_week]` → Sort by `day_of_week_num` (`Monday` ... `Sunday`)
   - `Calendar[DayOfWeek]` & `Calendar[DayOfWeekShort]` → Sort by `Calendar[DayOfWeekNum]`
4. **Configure Relationships**:
   - Create **One-to-Many (`1:*`)**, **Single** cross-filter direction:
     `Calendar[Date]` (One) → `Transactions[transaction_date]` (Many).
   - Mark `Calendar` as Date Table using `Calendar[Date]` (optional, recommended).
   - **Keep `ModelMetrics`, `PRCurveData`, `ROCCurveData`, and `ValidationCostCurve` DISCONNECTED** from `Transactions` and `Calendar` so transaction slicers never corrupt fixed global holdout model metrics.

### Step C — Add DAX Measures
1. In the semantic model / report editor, add every measure from [FraudGuard_DAX_Measures.dax](FraudGuard_DAX_Measures.dax) (attach transaction measures to `Transactions` and global benchmark measures to `ModelMetrics`).
2. Format percentages (`Fraud Rate`, `Precision`, `Recall`, `F1 Score`, `False Positive Rate`, `False Negative Rate`, `Detected Fraud Value Share`, `Estimated Cost Reduction %`) as `0.00%`.
3. Format monetary/cost measures (`Total Transaction Value`, `Average Transaction Amount`, `Actual Fraudulent Transaction Value`, `Detected Fraud Value`, `Missed Fraud Value`, `Investigation Cost`, `Estimated Error Cost`, `Cost Before Optimization`, `Cost After Optimization`, `Estimated Cost Reduction`) as Decimal Number `#,##0.00` (dataset currency units — **not** real bank USD or BDT).

> **Data Availability & Transparency Note (Section 5 Requirement):**
> `dashboard/fraud_predictions.csv` only stores predictions for the deployed model (**Logistic Regression** at the locked validation-optimized threshold `0.6776`), not predictions at the default `0.50` threshold. Therefore, `Cost Before Optimization` (`11,609.82`) and `Estimated Cost Reduction` (`2,241.48`) are computed directly from the disconnected `ModelMetrics` table (comparing `Logistic Regression | test | default` vs `optimized`) rather than fabricating transaction-level `0.50` scores.

### Step D — Create Report & Apply Theme
1. Click **Create report** → **Start from scratch** on `FraudGuard Semantic Model`.
2. **View** → **Themes** dropdown → **Browse for themes** → upload [FraudGuard_Theme.json](FraudGuard_Theme.json).
3. Verify canvas size is **16:9** (`1280 × 720` px) under **Format page** → **Canvas settings**.
4. Save report as **`FraudGuard — Fraud Risk Intelligence`**.

---

## 2. Five-Page Report Layout Specification (`FraudGuard — Fraud Risk Intelligence`)

Use consistent header bar (`#142638` rectangle at top `0..56 px` with white title + subtitle + page navigator buttons on every page) and light canvas `#F3F6FA` with crisp `#FFFFFF` cards.

### Page 1: `Executive Overview`
- **Top Slicer Bar (Sync across Pages 1, 2, 4, 5):**
  1. `Calendar[Date]` — **Between** date range slicer (`2020-12-13` to `2020-12-31`)
  2. `Transactions[category]` — Dropdown slicer (14 categories)
  3. `Transactions[state]` — Dropdown slicer (50 US states)
  4. `Transactions[risk_level]` — Tile/Dropdown slicer (`Critical`, `High`, `Moderate`, `Low`)
  *(Optional 5th slicer or filter pane: `Transactions[outcome]`)*
  - Add a **Reset filters** button (`Insert → Buttons → Reset` or Bookmark "Reset Filters" capturing default unfiltered state).
- **KPI Card Row (8 Cards — 2 rows of 4 or 8 compact cards):**
  1. `Total Transactions` (`83,358`) — Navy `#142638`
  2. `Actual Fraud` (`86`) — Red `#DC2626`
  3. `Fraud Rate` (`0.10%`) — Warning Orange `#D97706`
  4. `Recall` (Title: **Fraud Detection Recall**, `80.23%`) — Green `#16A34A`
  5. `Detected Fraud Value` (`47,173.84`) — Green `#16A34A`
  6. `Missed Fraud Value` (`2,963.34`) — Red `#DC2626`
  7. `Estimated Error Cost` (`9,368.34`) — Warning Orange `#D97706`
  8. `Investigation Cost` (`6,405.00`) — Teal `#087F8C`
- **Main Visual Grid (6 Charts):**
  1. **Fraud Trends Over Time** *(Line chart)*: X-axis = `Calendar[Date]`, Y-axis = `[Actual Fraud]` (`#DC2626`) and `[True Positives]` (`#16A34A`) *(serves both "Fraud trends over time" and "Actual fraud vs detected fraud" clearly)*.
  2. **Transaction Volume Over Time** *(Area or Column chart)*: X-axis = `Calendar[Date]`, Y-axis = `[Total Transactions]` (`#087F8C`).
  3. **Actual Fraud vs Detected Fraud** *(Clustered column chart)*: X-axis = `Transactions[category]` (top categories), Y-axis = `[Actual Fraud]` (`#DC2626`) and `[True Positives]` (`#16A34A`).
  4. **Fraud by Transaction Category** *(Horizontal bar chart)*: Y-axis = `Transactions[category]`, X-axis = `[Actual Fraud]` (sorted desc: `shopping_net` = 25, `grocery_pos` = 14, `misc_net` = 13).
  5. **Fraud by Geographic Location** *(Horizontal bar chart or Filled Map)*: Y-axis = `Transactions[state]`, X-axis = `[Actual Fraud]` / `[Missed Fraud Value]` (Top states by fraud: `PA` = 21, `NY` = 12, `MT` = 11, `AR` = 10; Top missed value: `MT` = `1,078.04`).
  6. **Classification Outcome Distribution** *(Donut chart)*: Legend = `Transactions[outcome]`, Values = `[Total Transactions]` (`TP` `#16A34A`, `TN` `#087F8C`, `FP` `#D97706`, `FN` `#DC2626`).

### Page 2: `Fraud and Risk Analysis`
- **Synced Slicers:** Same slicer bar as Page 1 (`Calendar[Date]`, `category`, `state`, `risk_level`) + Reset button.
- **Visuals (9 Analytics Panels):**
  1. **Fraud by Transaction Category** *(Clustered bar)*: `Transactions[category]` vs `[Actual Fraud]` (conditional formatting gradient `#087F8C` → `#DC2626`).
  2. **Fraud Rate by Category** *(Clustered bar)*: `Transactions[category]` vs `[Fraud Rate]` (`shopping_net` highest at `0.40%`, `misc_net` `0.32%`).
  3. **Categories with Highest Missed Fraud Value** *(Clustered bar)*: `Transactions[category]` vs `[Missed Fraud Value]` (`grocery_pos` `1,779.06`, `shopping_pos` `866.79`, `home` `168.06`, conditional red formatting `#DC2626`).
  4. **Fraud by Hour of Day** *(Column / Line chart)*: X-axis = `Transactions[hour_of_day]` (`0..23`), Y-axis = `[Actual Fraud]` & `[Fraud Rate]`.
  5. **Fraud by Day of Week** *(Clustered column)*: X-axis = `Transactions[day_of_week]` (sorted by `day_of_week_num`), Y-axis = `[Actual Fraud]`.
  6. **High-Risk Transaction Distribution** *(Stacked bar / Column)*: Axis = `Transactions[risk_level]` (`Critical`, `High`, `Moderate`, `Low`), Legend = `Transactions[outcome]`, Values = `[Total Transactions]`.
  7. **Geographic Fraud Analysis** *(Filled Map or Treemap/Bar)*: Location = `Transactions[state]`, Values = `[Actual Fraud]`, Tooltip = `[Total Transactions]`, `[Fraud Rate]`, `[Missed Fraud Value]`.
  8. **Transaction Amount Distribution** *(Clustered column)*: X-axis = `Transactions[amount_band]`, Y-axis = `[Total Transactions]` & `[Actual Fraud]` (secondary axis).
  9. **Fraud Score Distribution** *(Clustered column)*: X-axis = `Transactions[score_band]` (`0.0 - 0.1` to `0.9 - 1.0`), Y-axis = `[Total Transactions]` (log/secondary or `[Actual Fraud]` overlay).

### Page 3: `Machine Learning Performance`
> **Important Visual Banner:** Add a top callout text box: *"Fixed Global Evaluation Results (Held-Out Test Split by default). Disconnected from transaction-level slicers."*
- **Page-Local Slicers (using `ModelMetrics` only):**
  - `ModelMetrics[split]` (default selected: **`test`**)
  - `ModelMetrics[mode]` (default selected: **`optimized`**)
- **KPI / Selection Callout Cards (2 distinct callouts):**
  - **Selected Deployment Model (Lowest Validation Cost):** `Logistic Regression` (Validation Cost `15,809.50`, Test Cost `9,368.34`, Threshold `0.6776`)
  - **Best Ranking Model (Highest PR-AUC / ROC-AUC):** `XGBoost` (Test PR-AUC `0.7276`, Test ROC-AUC `0.9971`, Test Recall `95.35%`)
- **Visuals:**
  1. **Model Comparison Table (`ModelMetrics`)**: Columns = `model`, `threshold`, `pr_auc`, `roc_auc`, `precision`, `recall`, `f1`, `tp`, `fp`, `tn`, `fn`, `cost`, `selection_role`.
  2. **PR-AUC & ROC-AUC Comparison** *(Clustered bar/column)*: `ModelMetrics[model]` vs `[Model PR-AUC]` and `[Model ROC-AUC]`.
  3. **Precision, Recall & F1 Comparison** *(Clustered column)*: `ModelMetrics[model]` vs `[Model Precision]`, `[Model Recall]`, `[Model F1 Score]`.
  4. **Confusion Matrix Breakdown** *(Matrix / Stacked bar)*: `ModelMetrics[model]` vs `Model TP`, `Model FP`, `Model FN`, `Model TN` (plus an Image visual optionally showing `reports/figures/confusion_matrix.png` or formatted conditional table cells).
  5. **Held-Out Precision-Recall Curve** *(Line chart using `PRCurveData`)*: X-axis = `PRCurveData[recall]`, Y-axis = `PRCurveData[precision]`, Legend = `PRCurveData[model]` (add `prevalence_baseline` `0.0010` as reference line if desired).
  6. **Held-Out ROC Curve** *(Line chart using `ROCCurveData`)*: X-axis = `ROCCurveData[fpr]`, Y-axis = `ROCCurveData[tpr]`, Legend = `ROCCurveData[model]`.

### Page 4: `Financial Risk and Cost Optimization`
- **Disclaimer Banner:** *"All costs are simulated dataset units (Assumption: FP investigation cost = 5.0 units; FN missed fraud = transaction amount). Detected Fraud Value is intercepted fraud exposure, not verified bank profit/savings."*
- **KPI Cards (9 Financial Metrics):**
  1. `Total Transaction Value` (`5,757,324.82`)
  2. `Actual Fraudulent Transaction Value` (`50,137.18`)
  3. `Detected Fraud Value` (`47,173.84`)
  4. `Missed Fraud Value` (`2,963.34`)
  5. `Investigation Cost` (`6,405.00`)
  6. `Estimated Error Cost` (`9,368.34`)
  7. `Cost Before Optimization` (`11,609.82` — LR default `0.50` test cost)
  8. `Cost After Optimization` (`9,368.34` — LR optimized `0.6776` test cost)
  9. `Estimated Cost Reduction` (`2,241.48` / `19.31%`)
- **Charts:**
  1. **Cost Comparison Across Models (`ModelMetrics`, filtered `split=test`, `mode=optimized`)** *(Clustered bar)*: `Logistic Regression` (`9,368.34`), `Random Forest` (`8,993.98`), `XGBoost` (`10,076.15`) — plus include `mode=default` series (`11,609.82`, `7,117.22`, `6,110.69`) to explain why selection used **validation** cost (`LR = 15,809.50` lowest) without peeking at test!
  2. **Validation Threshold Optimization Curve (`ValidationCostCurve`)** *(Line chart)*: X-axis = `threshold`, Y-axis = `validation_cost`, Legend = `model` (shows exact minimum at `0.6776` for Logistic Regression).
  3. **Financial Risk by Category (`Transactions`)** *(Stacked bar)*: `Transactions[category]` vs `[Detected Fraud Value]` (`#16A34A`) and `[Missed Fraud Value]` (`#DC2626`) / `[Investigation Cost]` (`#D97706`).
  4. **Financial Risk Over Time (`Calendar` & `Transactions`)** *(Line/Area chart)*: `Calendar[Date]` vs `[Estimated Error Cost]`, `[Missed Fraud Value]`, and `[Investigation Cost]`.

### Page 5: `Transaction Explorer`
- **Synced Slicers:** `Calendar[Date]`, `category`, `state`, `risk_level`, plus `Transactions[outcome]` (`TP`, `FP`, `FN`, `TN`) slicer and Reset button.
- **Interactive Detail Table (`Transactions`):**
  Columns (exact order):
  `trans_num` | `timestamp` | `category` | `state` | `amount` | `fraud_score` | `actual_fraud` | `predicted_fraud` | `risk_level` | `outcome` | `estimated_cost`
- **Conditional Formatting:**
  - `outcome`: Background/Font color via `[Outcome Severity Color]` (`FN` → `#DC2626` critical red, `TP` → `#16A34A` green, `FP` → `#D97706` orange, `TN` → `#64748B`).
  - `risk_level`: Font/badge highlight (`Critical` → `#DC2626`, `High` → `#D97706`).
  - `fraud_score`: Data bar or color scale (`0.00` light → `1.00` `#DC2626`).
  - `estimated_cost`: Data bar (`#D97706` / `#DC2626`) to spotlight expensive missed fraud (`FN`) rows immediately.
- **Drill-Through Configuration:**
  - Add `Transactions[category]`, `Transactions[state]`, and `Transactions[outcome]` to the **Drill-through** well on Page 5 so right-clicking any bar/slice on Pages 1 or 2 drills straight into the matching transactions.

---

## 3. Executive Dashboard (`FraudGuard Executive Dashboard`)
1. Open the saved report **`FraudGuard — Fraud Risk Intelligence`** in Reading view.
2. On **Page 1 (`Executive Overview`)**, hover each key visual and click the **Pin visual** icon → **New dashboard** → name it **`FraudGuard Executive Dashboard`**.
3. Pin:
   - KPI cards: `Total Transactions`, `Actual Fraud`, `Fraud Rate`, `Recall`, `Detected Fraud Value`, `Missed Fraud Value`, `Estimated Error Cost`
   - `Fraud Trends Over Time`
   - `Fraud by Transaction Category`
   - `Classification Outcome Distribution`
   - From Page 4: `Estimated Cost Reduction` & `Cost Comparison Across Models`
4. Arrange tiles cleanly in a 16:9 grid.
   *(Note: If dashboard creation/pinning is disabled under your account/workspace setting, **`Page 1: Executive Overview`** of the interactive report serves as your executive dashboard.)*

---

## 4. Validation Benchmarks (Verified Directly Against Source Data)

After importing `FraudGuard_PowerBI_Data.xlsx` and creating the DAX measures, verify every unfiltered value on Page 1 / Page 3 / Page 4 matches these exact observed values:

| Metric / Check | Expected Value | Source |
|---|---|---|
| `Total Transactions` | `83,358` | `fraud_predictions.csv` |
| `Legitimate Transactions` | `83,272` | `fraud_predictions.csv` |
| `Actual Fraud` | `86` | `fraud_predictions.csv` |
| `Flagged Transactions` | `1,350` | `fraud_predictions.csv` |
| `Fraud Rate` | `0.10%` (`0.001032`) | `fraud_predictions.csv` |
| `True Positives` (`TP`) | `69` | `results.json` / `model_metrics.csv` |
| `False Positives` (`FP`) | `1,281` | `results.json` / `model_metrics.csv` |
| `False Negatives` (`FN`) | `17` | `results.json` / `model_metrics.csv` |
| `True Negatives` (`TN`) | `81,991` | `results.json` / `model_metrics.csv` |
| `Precision` | `5.11%` (`0.051111`) | `69 / (69 + 1281)` |
| `Recall` | `80.23%` (`0.802326`) | `69 / (69 + 17)` |
| `F1 Score` | `9.61%` (`0.096100`) | `2*P*R/(P+R)` |
| `False Positive Rate` | `1.54%` (`0.015383`) | `1281 / (1281 + 81991)` |
| `False Negative Rate` | `19.77%` (`0.197674`) | `17 / (17 + 69)` |
| `Total Transaction Value` | `5,757,324.82` | `SUM(amount)` |
| `Average Transaction Amount` | `69.07` | `5,757,324.82 / 83,358` |
| `Actual Fraudulent Transaction Value` | `50,137.18` | `SUM(amount where actual_fraud=1)` |
| `Detected Fraud Value` | `47,173.84` | `SUM(amount where outcome="TP")` |
| `Missed Fraud Value` | `2,963.34` | `SUM(amount where outcome="FN")` |
| `Investigation Cost` | `6,405.00` | `5 * 1,281` |
| `Estimated Error Cost` | `9,368.34` | `6,405.00 + 2,963.34` |
| `Cost Before Optimization` (LR test `0.50`) | `11,609.82` | `model_metrics.csv` |
| `Cost After Optimization` (LR test `0.6776`) | `9,368.34` | `model_metrics.csv` |
| `Estimated Cost Reduction` | `2,241.48` (`19.31%`) | `11,609.82 - 9,368.34` |
| Top category by `Actual Fraud` | `shopping_net` (`25` frauds, `0.40%` rate, `0.00` missed) | Verified from workbook |
| Top category by `Missed Fraud Value` | `grocery_pos` (`1,779.06` missed across `6` FNs) | Verified from workbook |
| Top state by `Missed Fraud Value` | `MT` (`1,078.04`), followed by `NY` (`643.08`) | Verified from workbook |
| `XGBoost` Test PR-AUC / ROC-AUC (`optimized`) | `0.7276` / `0.9971` (Cost `10,076.15`) | `model_metrics.csv` |
| `Random Forest` Test PR-AUC / ROC-AUC (`optimized`) | `0.6756` / `0.9954` (Cost `8,993.98`) | `model_metrics.csv` |
| `Logistic Regression` Test PR-AUC / ROC-AUC (`optimized`) | `0.0953` / `0.9869` (Cost `9,368.34`) | `model_metrics.csv` |

### Functional Verification Checklist (Run in Power BI Service after Building)
- [ ] **Slicer Filter Check:** Filter `category = shopping_net` → `Total Transactions = 6,211`, `Actual Fraud = 25`, `Fraud Rate = 0.40%`, `Recall = 100.00%`, `Missed Fraud Value = 0.00`.
- [ ] **Disconnected ModelMetrics Check:** While `category = shopping_net` is filtered, verify Page 3 `ModelMetrics` table and PR/ROC curves remain unchanged (`Logistic Regression` test cost stays `9,368.34`, `XGBoost` PR-AUC stays `0.7276`).
- [ ] **Reset Filters Check:** Click Reset / Clear filters → `Total Transactions` returns to `83,358` and `Actual Fraud` returns to `86`.
- [ ] **Save & Reload Check:** Save report, press `F5` to refresh browser, verify all 5 pages load with zero broken visuals or DAX errors.
- [ ] **Export Check:** Use **File → Export → PDF** to save a backup PDF snapshot. *(Note: **File → Download this file (.pbix)** in Power BI Service is often unavailable for semantic models created directly from web Excel imports or edited in Power BI Service — if disabled, keep the live Power BI Service report URL + exported PDF as your submission artifact.)*

---

## 5. University Presentation / Viva Demonstration Script (4-Mark Rubric)

1. **Executive Overview (1 min):** Point out the 8 KPI cards (`83,358` held-out chronological test transactions, `86` actual frauds, `80.23%` recall, `47,173.84` detected fraud value vs `2,963.34` missed) and explain the clean `#142638` / `#087F8C` banking theme.
2. **Live Dynamic DAX & Slicers (1 min):** Filter `category = grocery_pos` (highest missed fraud value `1,779.06`) and show KPI cards, `Fraud Rate`, `Investigation Cost`, and `Estimated Error Cost` updating dynamically, then drill through to Page 5 (`Transaction Explorer`) to inspect the `6` False Negatives (`FN` highlighted in red).
3. **Model Selection & Disconnected Architecture (1 min):** Switch to Page 3 (`Machine Learning Performance`), show that **transaction slicers do not alter global model benchmarks** because `ModelMetrics` is intentionally disconnected. Explain why **XGBoost** achieved the highest ranking quality (`PR-AUC = 0.7276`, `ROC-AUC = 0.9971`), while **Logistic Regression** was deployed because it achieved the lowest **validation** cost (`15,809.50` at threshold `0.6776`, avoiding test-set leakage).
4. **Simulated Financial Cost Optimization (1 min):** Show Page 4 (`11,609.82` default threshold cost → `9,368.34` optimized cost = `2,241.48` or `19.31%` reduction) and clearly state that costs are **illustrative dataset units**, not realized bank profit.
