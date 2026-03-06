# Machine Speed Prediction: A Step-by-Step Analysis Journey
## From Raw Data to Production-Ready ML Models

---

# Chapter 1: Where We Started

## The Problem

We have a paper manufacturing facility generating massive amounts of sensor data — 66 process variables recorded every minute, 24/7. The key question we wanted to answer:

> **"Can we predict Machine Speed using other process variables? And if so, which variables matter most?"**

Machine Speed is critical because it directly impacts production output, quality, and energy consumption. If we can predict it — or better yet, understand what drives it — operators can make smarter decisions.

## Our Data

We started with data spread across three locations on an external SSD:

```
📁 Primary Variables/csv/    → Main process variables
📁 QCS/csv/                  → Quality Control System data
📁 Refiner/csv/              → Refiner-specific measurements
```

We also had a mapping file (`variables_found.xlsx`) that told us which CSV column corresponds to which variable name — 63 variables in total.

**Time Period:** October 2018 to October 2022 (4 years of data!)
**Resolution:** 1-minute intervals
**Total Rows:** ~1.88 million data points

---

# Chapter 2: Loading and Cleaning the Data

## Step 1: Load the Target Variable

First, we loaded Machine Speed from `set48.csv`. This is what we're trying to predict.

```
Machine Speed loaded: 1,754,443 data points
Date range: 2018-10-04 to 2022-10-20
Value range: 0 to ~2500 (with shutdowns showing as drops to 0)
```

## Step 2: Load All 59 Process Variables

Next, we loaded all the other variables. This was tricky because:
- Files were in different folders
- Some had different date formats (Excel serial numbers vs strings)
- Column names didn't always match exactly

We built a smart loader that:
1. Searches all three folders for each file
2. Handles both date formats automatically
3. Does fuzzy matching on column names

**Result:** 59 variables loaded successfully, 1 failed (parsing error in set57.csv)

## Step 3: Merge Everything Together

We merged all variables into one big DataFrame, aligned by timestamp:

```
Combined DataFrame shape: (1,883,295 rows × 60 columns)
Date range: 2018-10-04 to 2022-10-26
```

## Step 4: Handle Missing Data

Here's where it got interesting. Not all sensors record at the same time, and some have gaps.

Some variables had 20-50% missing data! We couldn't just drop these rows (we'd lose too much), so we used a two-step imputation:

**Step 1: Time-based interpolation**
- For short gaps (≤5 consecutive missing values), we interpolated based on time
- This preserves the natural flow of the data

**Step 2: MICE (Multiple Imputation by Chained Equations)**
- For remaining gaps, we used an iterative imputer
- It predicts missing values using relationships between variables
- Much smarter than just filling with the mean!

```
Filled 45,000,000+ values via interpolation
MICE handled the remaining gaps
Final dataset: Complete, no missing values
```

---

# Chapter 3: Understanding Relationships (Correlation Analysis)

## Simple Correlation First

We started by computing Pearson correlation between each variable and Machine Speed.

**Top discoveries:**

| Variable | Correlation | What it means |
|----------|-------------|---------------|
| PIC-2362-407 (Headbox Static Head) | +0.796 | Strongest positive relationship |
| FFIC-2362-406 (Dilution Header Flow) | +0.762 | Very strong |
| FFIC-2024-112 (Primary Screen Flow) | +0.754 | Strong |
| LIC-2021-207 (Spill Tank Level) | -0.362 | Negative relationship |

## But Wait — What About Time Delays?

Here's where we got smarter. Simple correlation assumes everything happens simultaneously. But in a real process:
- Some variables **lead** Machine Speed (they change first, speed follows)
- Some variables **follow** Machine Speed (speed changes, they react)

We computed **lagged correlations** from -60 to +60 minutes:

```python
# Positive lag = variable leads speed (PREDICTIVE!)
# Negative lag = variable follows speed (REACTIVE)
# Zero lag = simultaneous
```

**This was a game-changer!** We discovered:

| Lag Type | Count | Meaning |
|----------|-------|---------|
| **Positive lag** | 14 variables | These PREDICT speed changes! |
| **Zero lag** | 7 variables | Directly coupled |
| **Negative lag** | 33 variables | These REACT to speed |

### Examples of Predictive Variables (Positive Lag):

| Variable | Best Lag | Interpretation |
|----------|----------|----------------|
| PIC-2365-490 | 60 min | Changes 1 hour before speed |
| LIC-2017-507 | 60 min | Tank levels lead by 1 hour |
| FIC-2005-504 | 14 min | Flow changes 14 min ahead |
| FFIC-2362-406 | 3 min | Dilution flow leads by 3 min |

This means if we see these variables change, we can predict what Machine Speed will do in the future!

---

# Chapter 4: Building the First ML Models

## Feature Selection

Based on our lag analysis, we selected 21 features:
- **14 with positive lag** (predictive) — shifted by their best lag time
- **7 with zero lag** (simultaneous) — used as-is

## Train/Test Split

We split chronologically (not randomly!) to simulate real prediction:
- **Training:** Oct 2018 - Dec 2021 (1.41 million rows)
- **Testing:** Dec 2021 - Oct 2022 (352,544 rows)

## Three Models Trained

### Model 1: Linear Regression (Baseline)
Simple, interpretable, fast. Our baseline to beat.

### Model 2: Random Forest
- 200 trees, Max depth: 20
- Handles non-linear relationships

### Model 3: Gradient Boosting
- 500 iterations, Learning rate: 0.1
- Usually the most accurate

*(Note: Gradient Boosting took almost 2 hours! We later switched to HistGradientBoosting which is 10-50x faster.)*

## Initial Results

Here's what we got from our first models:

![Model Evaluation - Original Models](ml_model_evaluation.png)

**What this image shows:**
- **Top row:** Actual vs Predicted scatter plots for all 3 models
  - Linear Regression (R² = 0.8642) - decent but scattered
  - Random Forest (R² = 0.9896) - very tight fit!
  - Gradient Boosting (R² = 0.9903) - best fit!
- **Middle row:** Residual (error) distributions - all centered around zero
- **Bottom row:** Model comparison bar chart + Feature Importance

| Model | Test R² | RMSE | MAE |
|-------|---------|------|-----|
| Linear Regression | 0.8642 | 206.82 | 80.73 |
| Random Forest | 0.9896 | 57.26 | 21.76 |
| **Gradient Boosting** | **0.9901** | **55.95** | 26.35 |

**Wait... 99% R²?!** That seemed too good to be true. And it was.

---

# Chapter 5: Something Smells Fishy (Overfitting Investigation)

## The Suspicion

An R² of 0.99 means our model explains 99% of the variance in Machine Speed. While possible, this is unusually high and often indicates:
1. **Data leakage** — A feature that "knows" the target
2. **Overfitting** — Model memorized training data

## The Investigation

We looked at the zero-lag features more closely:

| Feature | Correlation | Suspicion Level |
|---------|-------------|-----------------|
| PIC-2362-407 | 0.796 | OK - Control setpoint |
| **Machine Draw** | **0.527** | **HIGH** - Derived from speed? |
| FIC-2017-543 | 0.468 | OK - Controllable input |
| Second Section Draw | 0.088 | Medium - May be derived |

**Machine Draw** stood out. It's not an independent input — it's likely calculated FROM Machine Speed. Using it to predict speed is like using tomorrow's newspaper to predict today's stock prices!

---

# Chapter 6: Building Clean Models

## The Fix: Remove Suspicious Features

We created two "clean" model variants:

### Model A: Predictive-Only (14 features)
Only positive-lag features. These genuinely predict future speed.

### Model B: Predictive + Controllable (17 features)
14 lag features + 3 controllable zero-lag inputs:
- PIC-2362-407 (Headbox Static Head) — Operator setpoint
- FIC-2017-543 (Fine Screen Dilution) — Controllable
- FFIC-2017-403A (Fine Screen Rejects) — Controllable

**Removed:**
- ❌ Machine Draw (derived from speed)
- ❌ Second Section Draw (also derived)
- ❌ PIC-2166-204B (low correlation anyway)
- ❌ TAPPI Drying Rate (near-zero correlation)

## Clean Model Results

![Clean Model Comparison](clean_model_comparison_with_gb.png)

**What this image shows:**
- **Top row:** Actual vs Predicted scatter plots
  - Original GB (R² = 0.9901) - suspiciously perfect
  - Clean Model A (R² = 0.6369) - more realistic
  - Clean Model B (R² = 0.6618) - slightly better with controllable features
- **Bottom left:** R² comparison bar chart showing the dramatic drop
- **Bottom middle/right:** Feature importance for both clean models

### The Truth Revealed!

| Model | Features | Test R² | RMSE | MAE |
|-------|----------|---------|------|-----|
| Original (with Machine Draw) | 21 | **0.9901** | 56.0 | 26.3 |
| Model A (Predictive-only) | 14 | **0.6369** | 338.2 | 208.1 |
| Model B (Pred + Controllable) | 17 | **0.6618** | 326.4 | 167.6 |

**The R² dropped from 99% to 66%!** This confirms Machine Draw was causing massive data leakage. The clean models are more honest about what we can actually predict.

---

# Chapter 7: Visual Comparison

## Seeing is Believing

We created clear visualizations comparing Actual vs Predicted:

### Full Test Period (10 months)

![Full Period Comparison](comparison_full_period_clear.png)

**What this image shows:**
- **Black line:** Actual Machine Speed over the entire test period (Dec 2021 - Oct 2022)
- **Red line:** Model A predictions (Predictive-only, R² = 0.6369)
- **Green line:** Model B predictions (Pred+Ctrl, R² = 0.6618)
- You can see the models track the general trend but miss some of the rapid fluctuations
- The deep drops to zero are shutdowns — models struggle here (expected)

### 1-Week Detailed View

![1-Week Comparison](comparison_1week_clear.png)

**What this image shows:**
- Zoomed in to just 1 week of data
- **Black solid line:** Actual Machine Speed
- **Red/Green dashed lines:** Model predictions
- You can see the models capture the major movements (drops, rises)
- Some lag in responding to sudden changes
- Model B (green) tracks slightly better than Model A (red)

### Model Performance Summary

![Model Performance Comparison](model_performance_comparison.png)

**What this image shows:**
Three bar charts comparing all models:

1. **Test R² Comparison:**
   - Original GB: 0.9901 (purple) - artificially inflated
   - Model A: 0.6369 (red) - clean but lower
   - Model B: 0.6618 (green) - best clean model

2. **RMSE Comparison (Lower is Better):**
   - Original GB: 56.0
   - Model A: 338.2
   - Model B: 326.4

3. **MAE Comparison (Lower is Better):**
   - Original GB: 26.3
   - Model A: 208.1
   - Model B: 167.6

### Residual Analysis

![Residual Analysis](residual_analysis_comparison.png)

**What this image shows:**
- **Top row:** Residuals (errors) over time for both models
  - Model A: Mean = 115.08, Std = 317.99
  - Model B: Mean = 66.63, Std = 319.51
  - Orange lines show ±2 standard deviations
  - Most errors fall within bounds ✅

- **Bottom row:** Residual histograms
  - Both centered near zero (slight positive bias)
  - Approximately normal distribution ✅
  - Model B has lower mean error (66 vs 115)

---

# Chapter 8: What We Learned

## Key Finding #1: Machine Speed IS Predictable (But Not 99%!)

The clean models achieve R² ≈ 0.66, meaning we can explain about **66% of the variance** in Machine Speed using process variables. This is realistic and useful.

## Key Finding #2: Machine Draw Was a Trap

The original 99% R² was fake — caused by including Machine Draw, which is derived from speed itself. **Always question suspiciously good results!**

The R² drop from 0.99 to 0.66 shows that Machine Draw was responsible for ~33% of the "predictive power" — but it was cheating!

## Key Finding #3: Headbox Control is King

**PIC-2362-407 (Headbox Static Head Control)** is the most important controllable variable:
- Highest feature importance in clean models
- Directly controllable by operators

**Takeaway:** If operators want to influence speed, focus on Headbox settings.

## Key Finding #4: We Can See 1-60 Minutes Ahead

14 variables change BEFORE Machine Speed changes:
- Up to 60 minutes advance warning
- Most useful: PIC-2365-490, LIC-2017-507, FFIC-2362-406

**Takeaway:** Monitor these variables for early warning of speed changes.

## Key Finding #5: Model B is the Winner

Model B (17 features) outperforms Model A (14 features):
- R²: 0.6618 vs 0.6369
- MAE: 167.6 vs 208.1

The 3 controllable zero-lag features add meaningful predictive power without data leakage.

---

# Chapter 9: Recommendations

## For Operations

1. **Monitor Headbox Static Head (PIC-2362-407)** — It's the biggest driver of speed
2. **Watch the leading indicators** — When PIC-2365-490 or LIC-2017-507 change, speed will follow
3. **Use Model B for predictions** — Deploy it to forecast speed 1-60 minutes ahead

## For the Dashboard (Paperlytics)

1. Add a **"Predicted Speed"** widget showing Model B's forecast
2. Create **alerts** when leading indicators deviate from normal
3. Show **feature importance** so operators know what matters

## For Future Analysis

1. **Investigate why R² is 0.66** — What's the other 34%? Unmeasured variables? Random noise?
2. **Grade-specific models** — Different paper grades might have different relationships
3. **Anomaly detection** — Build models to detect unusual operating conditions
| **Which model to use?** | Model B (17 features, R² = 0.6618) |

---

