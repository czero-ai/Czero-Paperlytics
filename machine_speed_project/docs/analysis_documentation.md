# Machine Speed Correlation Analysis — Documentation

## 1. Overview & Objective

**What:** This analysis computes the correlation between ~58 process variables and Machine Speed (DRV39) on a paper machine. It includes standard (zero-lag) Pearson correlation and time-lagged correlation to identify which variables lead, follow, or move simultaneously with machine speed.

**Why:** The goal is to identify which upstream process variables are predictive of machine speed changes. Variables that change *before* machine speed changes (positive lag) are candidates for predictive monitoring or early-warning systems.

**Data:** Approximately 4 years of minute-resolution sensor data (October 2018 – October 2022) from a paper machine, covering stock preparation, refining, headbox, pressing, drying, water/effluent, utilities, and QCS quality measurements.

---

## 2. Data Sources

| Source | Description |
|--------|-------------|
| `variables_found.xlsx` | Mapping file with 63 rows. Maps each variable name to its CSV file and matched column name. |
| Primary Variables folder | CSVs with string-format datetime (`YYYY-MM-DD HH:MM:SS`) |
| QCS folder | CSVs with Excel serial number datetimes (days since 1899-12-30) |
| Refiner folder | CSVs with Excel serial number datetimes |
| `set48.csv` | Contains the target variable: `Machine Speed | DRV39` |

The datetime format difference between folders is handled automatically during loading — QCS and Refiner files use Excel serial dates converted via `pd.to_datetime(..., unit='d', origin='1899-12-30')`, while Primary Variables use standard string parsing.

---

## 3. Data Loading & Alignment (Cells 1–5)

### File Discovery
Each variable in `variables_found.xlsx` maps to a CSV file name (e.g., `set48.csv`, `SET 112.xls`). The notebook searches across all three data folders (Primary Variables, QCS, Refiner) using case-insensitive matching and `.xls → .csv` extension mapping.

### Datetime Parsing
- **Primary Variables:** parsed from string format `YYYY-MM-DD HH:MM:SS`
- **QCS & Refiner:** parsed from Excel serial date numbers (float values representing days since 1899-12-30)

### Variable Matching
The user's list of ~60 variable names is matched against `variables_found.xlsx` using:
1. Direct match on the `Matched CSV Column` field
2. Partial/substring match on `Variable Name` as a fallback

### Alignment
All loaded series are joined into a single DataFrame using an **outer join** on the datetime index, which is rounded to the nearest minute. This preserves all timestamps from all sensors but introduces NaN values where a given sensor has no reading at a particular time.

### Result
- **58 variables** loaded successfully
- **2 variables failed:**
  - `FI-2336-131` (2nd Top Felt Uhle Box Flow) — file `set99 (1).csv` not found in any folder
  - `First Press Draw` — CSV parse error (malformed data at line 1,911,716)
- Combined DataFrame shape: **1,883,295 rows × 59 columns** (58 features + Machine Speed)
- Date range: 2018-10-04 to 2022-10-26

---

## 4. Data Quality Assessment (Cell 6)

Before any imputation, the notebook computes and visualizes data quality:

- **Missingness summary table:** For each variable, shows the count of non-NaN values, total rows, and percentage missing. Variables range from ~3% missing (those with nearly complete coverage of the full date range) to >98% missing (e.g., `Bone Dry Last Scan` with only 37,141 data points out of 1.88 million rows).

- **Bar chart:** Variables sorted by % missing, color-coded green (<20%), orange (20–50%), red (>50%).

- **Availability heatmap:** A time-vs-variable grid showing green where data is present and red where missing. This reveals that some sensors started recording later (e.g., QCS variables began mid-2019), and some stopped early (e.g., wet-end variables ending August 2022).

- **Overlap with Machine Speed:** The count of rows where both the variable and Machine Speed have valid data. This is the effective sample size for correlation calculations before imputation.

---

## 5. Imputation — Why & How (Cell 7)

### Why Imputation Is Needed

The outer join creates NaN values wherever a sensor lacks data at a given timestamp. Different sensors have different date ranges (some start in Oct 2018, others in Feb or May 2019) and different outage patterns (maintenance, sensor failures). Without imputation, correlation calculations would use only the intersection of available data for each pair, resulting in inconsistent and reduced sample sizes.

### Step 1 — Time-Based Linear Interpolation

- **What it does:** For each variable independently, draws a straight line between consecutive known values and fills in the NaN values along that line.
- **`limit=5` parameter:** Only fills gaps of 5 or fewer consecutive missing minutes. Gaps longer than 5 minutes (e.g., during shutdowns or extended outages) are left as NaN. This prevents the interpolation from drawing unrealistic straight lines across long periods where the true values are unknown.
- **Key property:** Original measured values are never changed — only NaN cells are filled.

### Step 2 — MICE (Multiple Imputation by Chained Equations)

- **What it does:** Fills remaining NaN values (gaps longer than 5 minutes that interpolation skipped) using the `IterativeImputer` from scikit-learn.
- **How it works:**
  1. For each variable that still has missing values, a BayesianRidge regression model is fitted using all other variables as predictors.
  2. The missing values are predicted (imputed) based on the values of the other variables at the same timestamp.
  3. This process iterates across all variables multiple times (10 iterations), because each variable's imputed values improve as the other variables' imputations improve.
- **Parameters:**
  - `max_iter=10` — number of full passes over all variables
  - `random_state=42` — ensures reproducible results
  - Default estimator: `BayesianRidge` (a regularized linear regression)
- **Key property:** This is not random fill — it is regression-based prediction. If, for example, headbox pressure and machine speed are correlated, then a missing headbox pressure value is predicted from the machine speed and other variables at that timestamp. Original and previously interpolated values are never changed.

### Output

The fully imputed dataset is saved as `imputed_data.csv`. The working DataFrame for all downstream analysis (correlation, lagged correlation) contains only rows where Machine Speed has a valid value.

---

## 6. Pearson Correlation (Cell 8)

### What Pearson r Measures

The Pearson correlation coefficient (r) quantifies the strength and direction of a **linear** relationship between two variables:

| r value | Interpretation |
|---------|---------------|
| +1.0 | Perfect positive linear relationship |
| +0.5 to +1.0 | Strong positive |
| +0.3 to +0.5 | Moderate positive |
| 0 to +0.3 | Weak positive |
| 0 | No linear relationship |
| -0.3 to 0 | Weak negative |
| -0.5 to -0.3 | Moderate negative |
| -1.0 to -0.5 | Strong negative |
| -1.0 | Perfect negative linear relationship |

### Computed On

The imputed dataset (after both interpolation and MICE), using all rows where Machine Speed is present.

### Visualizations

1. **Bar chart:** All 58 variables sorted by correlation with Machine Speed. Blue bars = positive correlation (variable increases as speed increases), red bars = negative correlation (variable decreases as speed increases). Dashed lines at |r| = 0.3 mark the threshold for moderate correlation.

2. **Heatmap:** The full pairwise correlation matrix for all variables plus Machine Speed. The first row/column shows each variable's correlation with Machine Speed (the most relevant information). The rest of the matrix shows inter-variable correlations, which is useful for spotting redundant variables (pairs of variables that are highly correlated with each other, providing the same information).

---

## 7. Lagged Correlation (Cell 9)

### Why Lagged Correlation

In an industrial process, cause and effect are rarely instantaneous. A change in refiner power or headbox pressure may take several minutes to propagate through the system and affect machine speed. Standard Pearson correlation (lag = 0) only captures simultaneous relationships. Lagged correlation reveals time-delayed relationships.

### How It Works

For each of the 58 variables:
1. The variable's time series is shifted by every integer offset from -60 to +60 minutes.
2. At each shift, the Pearson r between the shifted variable and (unshifted) Machine Speed is computed.
3. The "best lag" is the shift that produces the highest |r| (strongest correlation, regardless of sign).

### Lag Convention

| Lag value | Meaning |
|-----------|---------|
| Positive (e.g., +10) | The variable is shifted forward by 10 minutes, meaning the variable's value from 10 minutes AGO is compared to the current machine speed. The variable changes BEFORE speed → **predictive / potential cause**. |
| Zero | Simultaneous relationship — no time offset. |
| Negative (e.g., -10) | The variable is shifted backward by 10 minutes, meaning the variable's value from 10 minutes in the FUTURE is compared to the current machine speed. The variable changes AFTER speed → **effect / consequence**. |

### Lag-Correlation Curves

For the top 10 most correlated variables, individual plots show how the correlation coefficient varies across the full -60 to +60 minute lag range. Key features:

- **Peaked curves:** A clear peak at a specific lag indicates a well-defined time delay in the relationship.
- **Flat curves:** Little variation across lags suggests the relationship is not time-dependent (or is very weak).
- **Red marker:** Indicates the best lag (maximum |r|) for that variable.

---

## 8. Filtered Summary by Lag Direction (Cell 11)

### Excluded Variables

Five variables are removed from the final summary because they are **not independent** of machine speed — they are derived from it, directly coupled to it, or are quality outputs rather than process inputs:

1. **Production Rate TPH** — directly derived from machine speed
2. **TPH (TPH)** — stock production tonnage, equivalent to production rate
3. **Now BW** — QCS basis weight measurement, an output not an input
4. **RCT Predicted** — a model-predicted quality value, not an independent sensor
5. **Avg** (Moisture Profile Scan Average) — QCS moisture output measurement

### Three Result Tables

The remaining 53 independent process variables are split into three groups:

1. **Positive Lag (predictive):** 14 variables where the best correlation occurs when the variable leads machine speed. These are the most valuable for predictive monitoring. Sorted by lag magnitude descending (longest lead time first).

2. **Zero Lag (simultaneous):** 7 variables where the strongest correlation is at zero lag. These are correlated with speed but provide no advance warning.

3. **Negative Lag (effects):** 32 variables where the best correlation occurs when the variable follows machine speed. These confirm downstream impacts but are not useful for prediction.

---

## 9. How to Interpret Results

### Finding Predictive Variables

The most actionable results are variables with:
- **High |r|** (strong correlation) — the variable reliably tracks machine speed
- **Positive lag** — the variable changes before speed does
- **Larger positive lag** — more minutes of advance warning

For example, a variable with `r = 0.76` at `lag = +3` means it has a strong positive correlation with machine speed and changes 3 minutes before speed does.

### Lag Value = Lead Time

The positive lag value directly indicates how many minutes of advance warning the variable provides. A variable at lag +60 changes a full hour before machine speed responds; a variable at lag +1 provides only 1 minute of notice.

### Negative Lag = Downstream Effects

Variables with negative best lag are consequences of speed changes, not causes. For example, dryer section pressure changing 5 minutes after a speed change is an expected downstream effect. These are not useful for prediction but confirm known process dynamics.

### Correlation Is Not Causation

A high correlation (even with a time lag) does not prove that one variable causes the other. Possible confounds include:

- **Common cause:** Both variables may respond to a third, unmeasured variable (e.g., a grade change or operator intervention).
- **Indirect relationship:** The correlated variable may be correlated with a true causal variable rather than being causal itself.
- **Coincidental trends:** Long-term trends (e.g., seasonal effects, equipment aging) can inflate correlations.

### Data Quality Considerations

Variables with high original missingness (>50% before imputation) have a large proportion of imputed values. Their correlation estimates are less reliable because:
- Interpolated values assume linear behavior between known points
- MICE-imputed values are regression predictions, which tend to smooth out true variability and can artificially inflate correlations with the predictor variables (including Machine Speed)

Variables like `Bone Dry Last Scan` (98% missing) should be interpreted with particular caution.

---

## 10. Caveats & Limitations

1. **Pearson captures only linear relationships.** Non-linear relationships (e.g., a variable that affects speed only above a threshold) will show a weak Pearson r even if the true relationship is strong. Techniques like mutual information or non-linear regression would be needed to detect these.

2. **MICE imputation quality depends on inter-variable correlation.** If the variables used as predictors in MICE are themselves weakly correlated with the target variable, the imputed values will be close to the variable's mean — adding noise rather than signal. For variables with very high missingness, the imputed values may not reflect true process behavior.

3. **Lag search window is bounded at ±60 minutes.** Variables whose true best lag falls beyond this range (e.g., a stock preparation variable that affects speed 2 hours later) will show their best lag pinned at the boundary (±60). The lag-correlation curves for these variables will show a trend continuing toward the boundary edge, suggesting the true peak lies outside the search window.

4. **Two variables failed to load:**
   - `FI-2336-131` (2nd Top Felt Uhle Box Flow) — source file `set99 (1).csv` not found
   - `First Press Draw` — CSV parsing error at line 1,911,716 (malformed data)

5. **Minute-level resolution.** The data is rounded to the nearest minute. Sub-minute dynamics (e.g., fast control loops) are not captured. For very fast process responses, the true lag may be less than 1 minute and appear as lag = 0.

6. **Stationarity not enforced.** The analysis does not detrend the data or check for stationarity. Long-term trends (e.g., gradual equipment degradation, seasonal temperature changes) can inflate correlations between variables that are not causally related.

---

## Cell-by-Cell Reference

| Cell | Purpose |
|------|---------|
| 1 | Install openpyxl dependency |
| 2 (Imports) | Import libraries, define folder paths and target variable |
| 3 (Variable mapping) | Load `variables_found.xlsx`, build lookup dictionary |
| 4 (User variable list) | Define the user's list of ~60 variables, match to lookup |
| 5 (Load Machine Speed) | Load and parse `set48.csv`, extract Machine Speed series |
| 6 (Load all variables) | Load all 58 matched variables across 3 folders, merge via outer join |
| 7 (Data quality) | Compute and visualize missingness before imputation |
| 8 (Imputation) | Two-step imputation: time interpolation (limit=5) then MICE (IterativeImputer) |
| 9 (Pearson correlation) | Compute and visualize zero-lag Pearson r for all variables vs Machine Speed |
| 10 (Lagged correlation) | Compute Pearson r at lags -60 to +60 min, find best lag per variable |
| 11 (Summary & scatter) | Ranked summary table with categories, scatter plots for top 5 |
| 12 (Filtered by lag) | Remove 5 non-independent variables, split results by lag direction |
