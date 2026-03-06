# Machine Speed Prediction Project - Complete Guide

> **Last Updated:** March 2026
> **Project Goal:** Predict machine speed (DRV39) in paper manufacturing
> **Best Model:** Gradient Boosting (analysis_55_model_A_improved)
> **Data Range:** October 2018 - October 2022 (4 years)

---

## Quick Start

### If you want to make predictions:
```python
import joblib
model = joblib.load('models/analysis_55_model_A_improved.joblib')
metadata = joblib.load('models/analysis_55_model_A_improved_metadata.joblib')
```

### If you want to understand the analysis:
Open `notebooks/analysis_55.ipynb`

### If you want to see 30-minute predictions:
Open `notebooks/prediction_30min.ipynb`

---

## Project Overview

**What does this predict?**
Machine speed (DRV39) - the speed at which the paper machine operates, measured in feet per minute (FPM).

**Why is this important?**
Predicting machine speed helps:
- Anticipate production issues
- Optimize process parameters
- Reduce downtime

**Key Data Points:**
- 4 years of historical data (Oct 2018 - Oct 2022)
- 59 process variables analyzed
- 46 variables selected for final model
- Predictions at 30-minute resolution

---

## Folder Structure

```
machine_speed_project/
│
├── data/                   # Source data (DO NOT DELETE)
│   ├── analysis_55_imputed_data_clean.csv  # Clean imputed data (955MB) - PRIMARY
│   ├── primary_variables_cleaned.csv       # Cleaned variables (300MB)
│   ├── production_clean_data.csv           # Production ready (808MB)
│   ├── 30min_full_predictions.csv          # Final predictions (235MB)
│   ├── prediction.csv                      # Full resolution predictions
│   ├── vinformation.csv                    # Variable definitions
│   ├── variables_found.xlsx                # Variable mapping
│   ├── BCVariable.csv                      # BC variable reference
│   └── sct_du_abnormal.csv                 # Abnormal SCT data
│
├── docs/                   # Documentation
│   ├── README.md                    # Project overview
│   ├── CODEBASE.md                  # Code structure guide
│   ├── ANALYSIS_REPORT.md           # Analysis findings
│   ├── UPDATES.md                   # Feature update log
│   ├── analysis_documentation.md    # Analysis methodology
│   ├── dataplan.md                  # Data planning
│   ├── machinelearning.md           # ML approach
│   ├── AWS_DEPLOYMENT_PLAN.md       # Deployment guide
│   └── RESPONSIVE_DESIGN.md         # UI design specs
│
├── models/                 # Trained models (PRODUCTION READY)
│   ├── analysis_55_model_A_improved.joblib      # BEST MODEL (909KB)
│   ├── analysis_55_model_A_improved_metadata.joblib
│   ├── analysis_55_model_A_gb.joblib            # Original Model A (1.9MB)
│   ├── analysis_55_model_A_metadata.joblib
│   ├── analysis_55_model_A_corrected.joblib     # Corrected version
│   ├── analysis_55_model_B_gb.joblib            # Alternative Model B
│   ├── analysis_55_model_B_metadata.joblib
│   ├── analysis_55_model_C_gb.joblib            # Alternative Model C
│   ├── analysis_55_model_C_metadata.joblib
│   ├── 30min_prediction_model.joblib            # 30-min specific model
│   ├── 30min_model_features.joblib              # 30-min features
│   └── metadata.joblib                          # General metadata
│
├── notebooks/              # Jupyter notebooks
│   ├── analysis_55.ipynb            # Main 55-variable analysis (CURRENT)
│   ├── machine_speed_prediction.ipynb # ML model development
│   ├── prediction_30min.ipynb       # 30-minute predictions
│   └── model_comparison_analysis.ipynb # Model comparisons
│
├── results/                # Analysis outputs & metrics
│   ├── 30min_optimal_values.csv             # Optimal parameters
│   ├── 30min_sensitivity_analysis.csv       # Sensitivity analysis
│   ├── 30min_prediction_variables.csv       # Variables used
│   ├── 30min_feature_importance.csv         # Feature weights
│   ├── 30min_correlations.csv               # Correlations
│   ├── 30min_feature_summary.csv            # Feature summary
│   ├── 30min_model_features.csv             # Model features
│   ├── 30min_input_variables_reference.csv  # Input reference
│   ├── analysis_55_feature_importance.csv   # Feature importance
│   ├── analysis_55_feature_participation.csv
│   ├── analysis_55_model_a_46_variables.csv # 46 selected variables
│   ├── analysis_55_shap_contributions.csv   # SHAP values
│   └── analysis_55_shap_direction_guide.csv # SHAP directions
│
├── visualizations/         # Charts & plots
│   ├── 30min_*.png                  # 30-minute analysis plots
│   ├── model_*.png                  # Model performance plots
│   ├── comparison_*.png             # Comparison visualizations
│   ├── timeseries_*.png             # Time series plots
│   ├── plot_*.png                   # Standard ML plots
│   └── [other visualization PNGs]
│
├── plots/                  # Additional standard plots
│   └── [baseline ML visualization plots]
│
└── model_comparison_plots/ # Model comparison visualizations
    └── [A vs B vs C comparison charts]
```

---

## What to Use

### For Production Predictions:
| File | Purpose |
|------|---------|
| `models/analysis_55_model_A_improved.joblib` | Best trained model |
| `models/analysis_55_model_A_improved_metadata.joblib` | Model metadata |
| `results/analysis_55_model_a_46_variables.csv` | Required input features |

### For 30-Minute Predictions:
| File | Purpose |
|------|---------|
| `models/30min_prediction_model.joblib` | 30-min model |
| `data/30min_full_predictions.csv` | Pre-computed predictions |
| `notebooks/prediction_30min.ipynb` | Prediction workflow |

### For Understanding the Analysis:
| File | Purpose |
|------|---------|
| `notebooks/analysis_55.ipynb` | Full analysis walkthrough |
| `results/analysis_55_feature_importance.csv` | Feature importance |
| `model_comparison_plots/` | Visual comparisons |

---

## What NOT to Touch

| Item | Reason |
|------|--------|
| `data/analysis_55_imputed_data_clean.csv` | Primary clean data - 955MB |
| `data/primary_variables_cleaned.csv` | Source cleaned data |
| `models/analysis_55_model_A_improved.joblib` | Best model - don't overwrite |

---

## Model Comparison

| Model | Description | Use Case |
|-------|-------------|----------|
| **analysis_55_model_A_improved** | Latest improved version | RECOMMENDED |
| analysis_55_model_A_gb | Original Model A | Reference |
| analysis_55_model_B_gb | Alternative approach | Testing |
| analysis_55_model_C_gb | Third variant | Testing |
| 30min_prediction_model | 30-min specific | 30-min predictions |

---

## Key Variables (46 Selected Features)

The model uses 46 variables from the original 59. See:
- `results/analysis_55_model_a_46_variables.csv` for full list
- `results/30min_prediction_variables.csv` for 30-min specific

**Top Feature Categories:**
1. Machine speed related (DRV39)
2. Basis weight (Now_BW)
3. Headbox pressures
4. Press forces & draws
5. Refiner parameters
6. Steam & drying system
7. Suction/vacuum system

---

## Data Pipeline

```
Raw Data (External SSD)
    ↓
primary_variables_cleaned.csv (300MB)
    ↓
analysis_55_imputed_data_clean.csv (955MB)  ← USE THIS
    ↓
30min_full_predictions.csv (235MB)  ← FINAL OUTPUT
```

---

## How to Make Predictions

```python
import joblib
import pandas as pd

# Load model and metadata
model = joblib.load('models/analysis_55_model_A_improved.joblib')
metadata = joblib.load('models/analysis_55_model_A_improved_metadata.joblib')

# Load feature list
features_df = pd.read_csv('results/analysis_55_model_a_46_variables.csv')
features = features_df['variable'].tolist()

# Prepare your data (must have all features)
# X = your_data[features]
# predictions = model.predict(X)
```

---

## Notebook Guide

| Notebook | Purpose | When to Use |
|----------|---------|-------------|
| `analysis_55.ipynb` | Complete 55-variable analysis | Understanding the data |
| `machine_speed_prediction.ipynb` | ML model development | Retraining models |
| `prediction_30min.ipynb` | 30-minute predictions | Production predictions |
| `model_comparison_analysis.ipynb` | Compare A vs B vs C | Model selection |

---

## File Size Reference

| File | Size | Keep? |
|------|------|-------|
| analysis_55_imputed_data_clean.csv | 955MB | YES - Primary |
| production_clean_data.csv | 808MB | YES |
| primary_variables_cleaned.csv | 300MB | YES - Source |
| 30min_full_predictions.csv | 235MB | YES - Output |
| prediction.csv | 501MB | YES - Baseline |

---

## Related: React Dashboard

The React dashboard app is in the parent folder (`industrial-monitor/`). It visualizes the predictions from this ML project.

**To run the dashboard:**
```bash
cd /home/madhusoodhantg/Documents/Czero/industrial-monitor
npm install
npm run dev
```

**Dashboard files:**
- `src/` - React components
- `public/` - Static assets
- `package.json` - Dependencies

---

## Contact & Resources

- Project Location: `/home/madhusoodhantg/Documents/Czero/industrial-monitor/machine_speed_project/`
- React Dashboard: `/home/madhusoodhantg/Documents/Czero/industrial-monitor/`
- Related Project: `sct_prediction_project/` (SCT predictions)
