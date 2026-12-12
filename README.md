# FraudGuard | Financial Fraud Detection & Risk Analytics
20-mark assessment project, using the supplied Sparkov `fraudTest.csv.zip` only. All reported experiment results were actually computed from the upload. No fraudTrain.csv was used. Synthetic data; not evidence of bank production performance.

## Start here (Windows, VS Code / PowerShell)
1. Extract this project. Put your original ZIP in `data/raw/fraudTest.csv.zip` (omitted to avoid duplicating your upload).
2. Install Python 3.11/3.12 (training environment used 3.13). Open a terminal in the project root.
```
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
3. Open `dashboard/executive_dashboard.html` directly in your browser for the working offline dashboard (no server needed).
4. Run `streamlit run app.py` for live model replay. The app uses the saved models and test features; it does not fabricate transaction history. Only load trusted model artifacts.
5. Follow `dashboard/POWER_BI_SETUP.md` and `DAX_measures.txt` in Power BI Desktop to build the required native PBIX. The HTML dashboard is NOT a substitute for the rubric's Power BI requirement.

## Reproduce the experiment
```
python src/prepare.py --engine pandas --input data/raw/fraudTest.csv.zip
python src/test_temporal.py
python src/train.py
python src/verify_artifacts.py
python src/make_dashboard.py
```
Pandas + vectorized NumPy was used for the measured experiment because the execution environment lacked DuckDB/PyArrow and could not install them. The full dataset was used, no sampling except TreeSHAP (2,000 test rows). Cleaned and engineered data are compressed CSV files.

## Complete the DuckDB criterion on your computer
```
python src/duckdb_pipeline.py --input data/raw/fraudTest.csv.zip
python src/benchmark.py --input data/raw/fraudTest.csv.zip
python src/check_duckdb.py
```
The native SQL pipeline stages all fields as VARCHAR, casts and rejects invalid values, de-duplicates and computes strict prior-window SQL features. It writes Parquet to data/duckdb/. Its runtime and equivalence were NOT verified here. The benchmark uses identical projected CSV aggregation, fresh subprocesses, 3 runs, elapsed wall time and sampled peak process RSS; extraction is outside timing. Only Pandas was measured here. Report medians and actual DuckDB measurements after running locally; do not claim an improvement if none exists. The comparison checks results equality. Structurally malformed CSV causes a strict reader error rather than silently dropping rows; fix/quarantine such input before proceeding. No structurally malformed records were observed in this upload.

## Design and methods
- Use textual transaction datetime, because the original unix_time encodes a different year. Ignore original row index, personal fields and raw credit card numbers; card identifiers are pseudonymous hashes used for history, not model inputs. Coordinates are used only for distance, not direct model input. Do not publish datasets with identifiers, locations or sensitive data in a public repository.
- 21 numerical inputs, 70/15/15 chronological split, exact boundaries in results.json. No random split or oversampling. Historical features use earlier events only, including past transactions from prior partitions. Current and same-timestamp events excluded from history. No fraud labels are used in features. Zero-history indicators/sentinels provided. Synthetic timestamps have second resolution.
- Logistic Regression baseline, Random Forest and XGBoost ensembles. Fixed hyperparameters, class weighting, deterministic seeds. No exhaustive hyperparameter search. Class-weighted model scores are not calibrated probabilities.
- Cost: FP=5 units, FN=missed transaction amount (assumption), TP/TN=0. Not real bank costs, not verified currency. Optimize threshold independently per model on validation, select overall lowest validation cost (Logistic Regression); separately compare tree ensembles via AP/PR-AUC (XGBoost strongest). Test set evaluated after fixing thresholds; no test-based reselection. Validation/test fraud rates differ considerably. Low precision at optimized thresholds means analyst workload.
- AP is sklearn average_precision_score; PR-AUC is trapezoidal integration of PR curve. Both reported. SHAP is native XGBoost TreeSHAP on 2,000 holdout rows, explaining raw margins, not causal effects.
- Dashboard uses the validation-cost-selected model; model metrics table includes all three. Streamlit replays recorded transactions rather than claiming to be real-time banking integration.

## Layout
`src/` executable code and tests; `notebooks/` result walkthroughs; `data/processed/` cleaned and engineered data; `models/` serialized estimators and selection metadata; `reports/` measured results, plots, presentation and report; `dashboard/` CSVs, native Power BI guide, DAX, standalone interactive HTML. `architecture.png` is the pipeline diagram.

## Rubric completion status
Pillar 1: schema/quality checks and Pandas benchmark executed; DuckDB code included but must be run locally. Pillar 2: 21 causal features and leakage test executed. Pillar 3: all three models, PR-AUC, threshold optimization, TreeSHAP executed. Pillar 4: actual dashboard data, DAX and working HTML included; native PBIX requires Windows. Pillar 5: architecture, demo code, documentation and presentation included; Streamlit UI not launched in this environment. GitHub-ready structure, not uploaded to an account. No marks guaranteed.
