# SCT Prediction Project - Complete Guide

> **Last Updated:** March 2026
> **Project Goal:** Predict SCT (Short Span Compression Test) values in paper manufacturing
> **Best Model R²:** 0.7027 (Gradient Boosting)

---

## Quick Start

### If you want to make predictions:
```python
import joblib
model = joblib.load('models/sct_model_ultimate.joblib')
scaler = joblib.load('models/sct_scaler_ultimate.joblib')
```

### If you want to understand the analysis:
Open `notebooks/analysis.ipynb`

### If you want to see model performance:
Look at `visualizations/sct_ultimate_model_results.png`

---

## Project Overview

**What is SCT?**
SCT (Short Span Compression Test) measures the edgewise compressive strength of paper. It's measured every 90-120 minutes in the paper mill.

**Problem Statement:**
Predict the next SCT value based on process variables (machine speed, basis weight, pressures, etc.)

**Key Metrics:**
| Metric | Baseline | Achieved |
|--------|----------|----------|
| R² Score | 0.398 | **0.7027** |
| Target R² | 0.84 | In progress |
| MAE | - | 0.88 lbs |
| Acceptable Range | - | 86.1% |

---

## Folder Structure

```
sct_prediction_project/
│
├── config/                 # Configuration files
│   └── sct_production_config.json   # Production deployment settings
│
├── data/                   # Source data (DO NOT DELETE)
│   ├── merged_variables.csv         # Raw data (922MB) - PRIMARY SOURCE
│   └── selected_variables_merged.csv # Optimized subset (438MB)
│
├── docs/                   # Documentation & references
│   ├── backstory_sct.md             # Project background & context
│   ├── sct_features_ultimate.txt    # 360 features used in best model
│   ├── sct_final_features.txt       # 10 key features for production
│   ├── sct_features_v4.txt          # Feature list v4
│   ├── clean_model_comparison_with_gb.pdf
│   ├── ml_timeseries_prediction.pdf
│   ├── ModelAresult.pdf
│   └── nine Analysis.pdf
│
├── models/                 # Trained models (PRODUCTION READY)
│   ├── sct_model_ultimate.joblib    # BEST MODEL (R²=0.7027, 384KB)
│   ├── sct_scaler_ultimate.joblib   # Scaler for ultimate model
│   ├── sct_final_model.joblib       # Simplified production model
│   └── sct_final_scaler.joblib      # Scaler for final model
│
├── notebooks/              # Jupyter notebooks
│   ├── analysis.ipynb               # Main EDA & model development
│   ├── sct_prediction_90min.ipynb   # 90-minute prediction scenario
│   ├── sct_prediction_90min_executed.ipynb  # With outputs
│   └── sct_prediction_demo.ipynb    # Demo notebook
│
├── results/                # Analysis outputs & metrics
│   ├── sct_shap_importance.csv      # Feature importance (SHAP)
│   ├── sct_ultimate_cv_results.csv  # Cross-validation results
│   ├── sct_predictions_output.csv   # Model predictions
│   ├── sct_prediction_comparison.csv # Predictions vs actuals
│   └── [other analysis CSVs]
│
├── scripts/                # Python scripts (experiments)
│   ├── part6_code.py               # Feature engineering experiments
│   ├── part6_fixed.py              # Refined feature engineering
│   ├── part7_fixed.py              # Lag optimization
│   ├── part8_proper_model.py       # Full training pipeline
│   ├── part9_aggressive_fixes.py   # Final improvements (BEST)
│   └── predict_and_compare.py      # Validation script
│
└── visualizations/         # Charts & plots
    ├── sct_ultimate_model_results.png  # Best model performance
    ├── sct_shap_summary.png            # Feature importance plot
    ├── sct_model_comparison_plots.png  # Model comparisons
    └── [other visualization PNGs]
```

---

## What to Use

### For Production Deployment:
| File | Purpose |
|------|---------|
| `models/sct_model_ultimate.joblib` | Best trained model |
| `models/sct_scaler_ultimate.joblib` | Feature scaler |
| `config/sct_production_config.json` | Deployment settings |
| `docs/sct_final_features.txt` | Required input features |

### For Understanding the Model:
| File | Purpose |
|------|---------|
| `notebooks/analysis.ipynb` | Full analysis walkthrough |
| `results/sct_shap_importance.csv` | Which features matter most |
| `visualizations/sct_shap_summary.png` | Visual feature importance |

### For Retraining:
| File | Purpose |
|------|---------|
| `scripts/part9_aggressive_fixes.py` | Best training script |
| `data/merged_variables.csv` | Training data |
| `docs/sct_features_ultimate.txt` | Feature list to use |

---

## What NOT to Touch

| Item | Reason |
|------|--------|
| `data/merged_variables.csv` | Primary source data - no backup |
| `models/sct_model_ultimate.joblib` | Best model - don't overwrite |
| `models/sct_scaler_ultimate.joblib` | Required for predictions |

---

## Key Features (Top 10 by SHAP Importance)

1. `lag90_Rush_Drag_Current` (0.571) - Most important
2. `prev_sct_90min` (0.476) - Previous SCT value
3. `roll60_mean_Now_BW` (0.363) - 60-min rolling basis weight
4. `lag90_Now_BW` (0.233)
5. `lag90_Machine_Speed` (0.216)
6. `roll60_mean_Machine_Speed` (0.175)
7. `Now_BW_sq` - Basis weight squared
8. `BW_x_rush` - Interaction feature
9. `jet_wire_ratio`
10. `rush_per_bw`

---

## Model Comparison

| Model | Test R² | Status |
|-------|---------|--------|
| **sct_model_ultimate** | **0.7027** | BEST - Use this |
| sct_final_model | 0.4664 | Simplified for production |
| Baseline (prev SCT) | 0.398 | Reference only |

---

## How to Make Predictions

```python
import joblib
import pandas as pd

# Load model and scaler
model = joblib.load('models/sct_model_ultimate.joblib')
scaler = joblib.load('models/sct_scaler_ultimate.joblib')

# Load feature list
with open('docs/sct_features_ultimate.txt', 'r') as f:
    features = [line.strip() for line in f.readlines()]

# Prepare your data (must have all features)
# X = your_data[features]
# X_scaled = scaler.transform(X)
# predictions = model.predict(X_scaled)
```

---

## Experiment History

| Part | Script | What it did | Result |
|------|--------|-------------|--------|
| Part 6 | part6_code.py | Polynomial features, interactions | +85% improvement |
| Part 7 | part7_fixed.py | Lag optimization | Best lags: 15,30,60,90,120 min |
| Part 8 | part8_proper_model.py | Time-series CV, multiple models | R²=0.62 |
| Part 9 | part9_aggressive_fixes.py | Aggressive regularization | **R²=0.7027** |

---

## Data Details

- **Time Range:** May 2019 - October 2022
- **Total Rows:** 1.9 million minutes
- **SCT Measurements:** ~11,206 (0.69% of data)
- **Measurement Frequency:** Every 90-120 minutes
- **Variables:** 54 raw + 300+ engineered features

---

## Next Steps to Reach R²=0.84

1. Try deep learning models (LSTM, Transformer)
2. Get more sensor data if available
3. Build separate models per operating regime
4. Consult domain experts for hidden variables

---

## Contact & Resources

- Project Location: `/home/madhusoodhantg/Documents/Czero/industrial-monitor/sct_prediction_project/`
- Related Project: `industrial-monitor/` (React dashboard)
