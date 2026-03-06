"""
Machine Speed Prediction — Industrial Monitor
===============================================
Predicts Machine Speed (DRV39) from 15 process sensor variables using XGBoost.

Hybrid approach:
  - Full 15-feature model for 2019+ rows (all sensors available)
  - Reduced 4-feature model for pre-2019 rows (only 4 sensors recorded)
  - No predictions for machine-off rows (speed=0 or NaN)

Exports trained models as joblib artifacts for SageMaker deployment.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor
import joblib
import time
import os

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

TARGET = "Machine Speed | DRV39"

ALL_FEATURES = [
    "Now BW | FR1_BW1_CURV:ROUT",
    "Basis Weight Target | FR1_BW1PRDCT:TRGT",
    "3rd Dryer Section Differential Pressure Control  SP | PDIC-2367-119 SP",
    "3rd Dryer Section Pressure Control | PIC-2367-120",
    "3rd Dryer Section Blow Through Flow Control | FIC-2367-122",
    "TAPPI Drying Rate-32 Cans",
    "Production Rate TPH",
    "steam per ton",
    "Total Headbox flow",
    "Headbox Flow | HBVOITH1:QTOT",
    "Headbox Static Head Control | PIC-2362-407",
    "SEC For Refiners (New)",
    "Rush Drag Current | HBVOITH1:RDCR",
    "Second Press Draw",
    "Uhle box total flow",
]

# The only 4 sensors recorded during pre-2019 (2018) operation
REDUCED_FEATURES = [
    "3rd Dryer Section Pressure Control | PIC-2367-120",
    "3rd Dryer Section Blow Through Flow Control | FIC-2367-122",
    "Headbox Static Head Control | PIC-2362-407",
    "Second Press Draw",
]

CLEANED_CSV = "primary_variables_cleaned.csv"
LINKED_CSV = "prediction.csv"
TRAIN_BOUNDARY = "2019-06-17 13:04:00"  # earliest timestamp in cleaned data

MODEL_DIR = "models"
PLOT_DIR = "plots"


def load_cleaned_data():
    """Load the cleaned dataset (no NaN, no zero-speed rows)."""
    df = pd.read_csv(CLEANED_CSV, index_col=0, parse_dates=True)
    print(f"Cleaned data loaded: {df.shape[0]:,} rows, {df.shape[1]} columns")
    print(f"  Time range: {df.index.min()} to {df.index.max()}")
    return df


def load_linked_data():
    """Load the full linked dataset (includes machine-off and pre-2019 rows)."""
    df = pd.read_csv(LINKED_CSV, index_col=0, parse_dates=True)
    print(f"Linked data loaded: {df.shape[0]:,} rows, {df.shape[1]} columns")
    print(f"  Time range: {df.index.min()} to {df.index.max()}")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# 1. Exploratory Data Analysis
# ─────────────────────────────────────────────────────────────────────────────

def run_eda(df):
    """Print summary stats and save EDA plots."""
    os.makedirs(PLOT_DIR, exist_ok=True)

    print("\n" + "=" * 60)
    print("EXPLORATORY DATA ANALYSIS")
    print("=" * 60)

    print(f"\nTarget: {TARGET}")
    print(df[TARGET].describe())

    # Speed distribution
    fig, ax = plt.subplots(figsize=(10, 4))
    df[TARGET].hist(bins=100, ax=ax, edgecolor="black", alpha=0.7)
    ax.set_xlabel("Machine Speed (RPM)")
    ax.set_ylabel("Count")
    ax.set_title("Machine Speed Distribution")
    plt.tight_layout()
    fig.savefig(f"{PLOT_DIR}/plot_speed_distribution.png", dpi=150)
    plt.close(fig)
    print(f"  Saved {PLOT_DIR}/plot_speed_distribution.png")

    # Correlation heatmap
    fig, ax = plt.subplots(figsize=(14, 10))
    corr = df.corr()
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", ax=ax, square=True)
    ax.set_title("Feature Correlation Matrix")
    plt.tight_layout()
    fig.savefig(f"{PLOT_DIR}/plot_correlation.png", dpi=150)
    plt.close(fig)
    print(f"  Saved {PLOT_DIR}/plot_correlation.png")

    # Correlation with target
    target_corr = corr[TARGET].drop(TARGET).sort_values(ascending=False)
    print("\nCorrelation with Machine Speed:")
    for feat, val in target_corr.items():
        print(f"  {val:+.4f}  {feat}")

    return corr


# ─────────────────────────────────────────────────────────────────────────────
# 2. Train / Test Split (chronological)
# ─────────────────────────────────────────────────────────────────────────────

def split_data(df, train_ratio=0.8):
    """Chronological train/test split to avoid data leakage."""
    X = df[ALL_FEATURES]
    y = df[TARGET]

    split_idx = int(len(X) * train_ratio)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

    print(f"\nTrain: {len(X_train):,} rows  ({X_train.index.min()} to {X_train.index.max()})")
    print(f"Test:  {len(X_test):,} rows  ({X_test.index.min()} to {X_test.index.max()})")

    return X_train, X_test, y_train, y_test


# ─────────────────────────────────────────────────────────────────────────────
# 3. Model Training & Evaluation
# ─────────────────────────────────────────────────────────────────────────────

def train_full_model(X_train, y_train):
    """Train the full 15-feature XGBoost model on cleaned data."""
    model = XGBRegressor(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        tree_method="hist",
        random_state=42,
        n_jobs=-1,
    )
    start = time.time()
    model.fit(X_train, y_train)
    elapsed = time.time() - start
    print(f"  Full model (15 features) trained in {elapsed:.1f}s")
    return model


def train_reduced_model(df_linked):
    """
    Train the reduced 4-feature model on ALL operational rows from linked data.
    This includes 2018 rows so the model learns the pre-2019 operating regime.
    """
    op_mask = df_linked[TARGET].notna() & (df_linked[TARGET] > 0)
    has_feats = op_mask & df_linked[REDUCED_FEATURES].notna().all(axis=1)
    train_data = df_linked.loc[has_feats]

    model = XGBRegressor(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        tree_method="hist",
        random_state=42,
        n_jobs=-1,
    )
    start = time.time()
    model.fit(train_data[REDUCED_FEATURES], train_data[TARGET])
    elapsed = time.time() - start
    print(f"  Reduced model (4 features) trained on {len(train_data):,} rows in {elapsed:.1f}s")
    return model


def evaluate_model(model, X_test, y_test, label="Model"):
    """Evaluate a model and return metrics dict."""
    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)

    print(f"\n  {label}:")
    print(f"    R2:   {r2:.6f}")
    print(f"    MAE:  {mae:.2f} RPM")
    print(f"    RMSE: {rmse:.2f} RPM")

    return {"R2": r2, "MAE": mae, "RMSE": rmse, "predictions": y_pred}


# ─────────────────────────────────────────────────────────────────────────────
# 4. Diagnostic Plots
# ─────────────────────────────────────────────────────────────────────────────

def plot_results(y_test, y_pred, label="XGBoost"):
    """Save actual-vs-predicted, residuals, feature importance, and time-series plots."""
    os.makedirs(PLOT_DIR, exist_ok=True)
    residuals = y_test.values - y_pred

    # Actual vs Predicted scatter
    fig, ax = plt.subplots(figsize=(8, 8))
    sample = np.random.default_rng(42).choice(len(y_test), size=min(10000, len(y_test)), replace=False)
    ax.scatter(y_test.values[sample], y_pred[sample], alpha=0.3, s=5)
    ax.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], "r--", lw=1)
    ax.set_xlabel("Actual Machine Speed (RPM)")
    ax.set_ylabel("Predicted Machine Speed (RPM)")
    ax.set_title(f"Actual vs Predicted — {label}\nR2={r2_score(y_test, y_pred):.4f}")
    plt.tight_layout()
    fig.savefig(f"{PLOT_DIR}/plot_actual_vs_predicted.png", dpi=150)
    plt.close(fig)

    # Residual plots
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].hist(residuals, bins=100, edgecolor="black", alpha=0.7)
    axes[0].set_xlabel("Residual (RPM)")
    axes[0].set_ylabel("Count")
    axes[0].set_title("Residual Distribution")

    axes[1].scatter(y_pred[sample], residuals[sample], alpha=0.3, s=5)
    axes[1].axhline(0, color="r", linestyle="--", lw=1)
    axes[1].set_xlabel("Predicted (RPM)")
    axes[1].set_ylabel("Residual (RPM)")
    axes[1].set_title("Residuals vs Predicted")
    plt.tight_layout()
    fig.savefig(f"{PLOT_DIR}/plot_residuals.png", dpi=150)
    plt.close(fig)

    # Time series slice
    fig, ax = plt.subplots(figsize=(16, 5))
    slice_len = min(5000, len(y_test))
    ax.plot(y_test.index[:slice_len], y_test.values[:slice_len], label="Actual", alpha=0.7)
    ax.plot(y_test.index[:slice_len], y_pred[:slice_len], label="Predicted", alpha=0.7)
    ax.set_xlabel("Time")
    ax.set_ylabel("Machine Speed (RPM)")
    ax.set_title(f"Actual vs Predicted Over Time — {label}")
    ax.legend()
    plt.tight_layout()
    fig.savefig(f"{PLOT_DIR}/plot_time_series.png", dpi=150)
    plt.close(fig)

    print(f"\n  Plots saved to {PLOT_DIR}/")


def plot_feature_importance(model, feature_names):
    """Save feature importance bar chart."""
    os.makedirs(PLOT_DIR, exist_ok=True)
    importances = pd.Series(model.feature_importances_, index=feature_names).sort_values(ascending=True)

    fig, ax = plt.subplots(figsize=(8, 6))
    importances.plot.barh(ax=ax)
    ax.set_title("Feature Importance (XGBoost)")
    ax.set_xlabel("Importance")
    plt.tight_layout()
    fig.savefig(f"{PLOT_DIR}/plot_feature_importance.png", dpi=150)
    plt.close(fig)

    print("\nFeature importance (descending):")
    for feat, imp in importances.iloc[::-1].items():
        print(f"  {imp:.4f}  {feat}")


# ─────────────────────────────────────────────────────────────────────────────
# 5. Hybrid Prediction on Linked Data
# ─────────────────────────────────────────────────────────────────────────────

def predict_linked(model_full, model_reduced, df_linked):
    """
    Apply hybrid predictions to the full linked dataset.

    Rules:
      - Machine-off rows (speed=0 or NaN): no prediction (NaN)
      - 2019+ operational rows: full 15-feature model with forward-fill
      - Pre-2019 operational rows: reduced 4-feature model (raw features)
    """
    print("\n" + "=" * 60)
    print("HYBRID PREDICTION ON LINKED DATA")
    print("=" * 60)

    if "Predicted Machine Speed" in df_linked.columns:
        df_linked.drop(columns=["Predicted Machine Speed"], inplace=True)

    speed = df_linked[TARGET]
    op_mask = speed.notna() & (speed > 0)
    post_mask = op_mask & (df_linked.index >= TRAIN_BOUNDARY)
    pre_mask = op_mask & (df_linked.index < TRAIN_BOUNDARY)

    print(f"  Total rows:          {len(df_linked):,}")
    print(f"  Operational:         {op_mask.sum():,}")
    print(f"    Post-2019 (full):  {post_mask.sum():,}")
    print(f"    Pre-2019 (reduced):{pre_mask.sum():,}")
    print(f"  Machine-off/NaN:     {(~op_mask).sum():,}")

    df_linked["Predicted Machine Speed"] = np.nan

    # Post-2019: full model with forward-fill
    X_ffill = df_linked[ALL_FEATURES].ffill()
    df_linked.loc[post_mask, "Predicted Machine Speed"] = model_full.predict(
        X_ffill.loc[post_mask]
    )

    # Pre-2019: reduced model with raw features (ffill + bfill for edge NaNs)
    X_pre = df_linked.loc[pre_mask, REDUCED_FEATURES].ffill().bfill()
    can_predict = X_pre.notna().all(axis=1)
    if can_predict.sum() > 0:
        df_linked.loc[X_pre.index[can_predict], "Predicted Machine Speed"] = (
            model_reduced.predict(X_pre.loc[can_predict])
        )

    skipped = pre_mask.sum() - can_predict.sum()
    if skipped > 0:
        print(f"  Skipped {skipped} pre-2019 rows (features still NaN after fill)")

    print("  Predictions applied.")
    return df_linked


# ─────────────────────────────────────────────────────────────────────────────
# 6. Verification
# ─────────────────────────────────────────────────────────────────────────────

def verify_predictions(df_linked):
    """Print verification stats to confirm correctness."""
    print("\n" + "=" * 60)
    print("VERIFICATION")
    print("=" * 60)

    speed = df_linked[TARGET]
    pred = df_linked["Predicted Machine Speed"]
    op_mask = speed.notna() & (speed > 0)

    zero_mask = speed.notna() & (speed == 0)
    nan_mask = speed.isna()

    zero_with_pred = pred[zero_mask].notna().sum()
    nan_with_pred = pred[nan_mask].notna().sum()
    op_with_pred = pred[op_mask].notna().sum()
    op_missing = pred[op_mask].isna().sum()

    print(f"  Zero-speed rows with predictions:     {zero_with_pred} (expect 0)")
    print(f"  NaN-speed rows with predictions:      {nan_with_pred} (expect 0)")
    print(f"  Operational rows with predictions:    {op_with_pred:,}")
    print(f"  Operational rows missing predictions: {op_missing}")

    # Per-year breakdown
    op_pred = df_linked.loc[op_mask & pred.notna()].copy()
    op_pred["year"] = op_pred.index.year

    print("\n  Per-year performance:")
    print(f"  {'Year':<6} {'Mean Residual':>14} {'MAE':>8} {'R2':>8} {'Count':>10}")
    print(f"  {'-'*50}")
    for yr, grp in op_pred.groupby("year"):
        actual = grp[TARGET]
        predicted = grp["Predicted Machine Speed"]
        r = actual - predicted
        r2 = r2_score(actual, predicted)
        mae = mean_absolute_error(actual, predicted)
        print(f"  {yr:<6} {r.mean():>+14.2f} {mae:>8.2f} {r2:>8.4f} {len(grp):>10,}")

    # Overall
    all_actual = df_linked.loc[op_mask & pred.notna(), TARGET]
    all_pred = pred[op_mask & pred.notna()]
    print(f"\n  Overall: R2={r2_score(all_actual, all_pred):.4f}, "
          f"MAE={mean_absolute_error(all_actual, all_pred):.2f} RPM")


# ─────────────────────────────────────────────────────────────────────────────
# 7. Export Models
# ─────────────────────────────────────────────────────────────────────────────

def export_models(model_full, model_reduced):
    """Save trained models as joblib files for deployment."""
    os.makedirs(MODEL_DIR, exist_ok=True)

    full_path = f"{MODEL_DIR}/xgb_full_15feat.joblib"
    reduced_path = f"{MODEL_DIR}/xgb_reduced_4feat.joblib"

    joblib.dump(model_full, full_path)
    joblib.dump(model_reduced, reduced_path)

    # Also save as native XGBoost format (for SageMaker built-in XGBoost)
    model_full.save_model(f"{MODEL_DIR}/xgb_full_15feat.json")
    model_reduced.save_model(f"{MODEL_DIR}/xgb_reduced_4feat.json")

    metadata = {
        "target": TARGET,
        "all_features": ALL_FEATURES,
        "reduced_features": REDUCED_FEATURES,
        "train_boundary": TRAIN_BOUNDARY,
        "full_model_config": model_full.get_params(),
        "reduced_model_config": model_reduced.get_params(),
    }
    joblib.dump(metadata, f"{MODEL_DIR}/metadata.joblib")

    print(f"\n  Models exported to {MODEL_DIR}/")
    print(f"    {full_path}")
    print(f"    {reduced_path}")
    print(f"    {MODEL_DIR}/xgb_full_15feat.json")
    print(f"    {MODEL_DIR}/xgb_reduced_4feat.json")
    print(f"    {MODEL_DIR}/metadata.joblib")


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    start_total = time.time()

    # ── Load data ──
    print("=" * 60)
    print("LOADING DATA")
    print("=" * 60)
    df_clean = load_cleaned_data()
    df_linked = load_linked_data()

    # ── EDA ──
    run_eda(df_clean)

    # ── Train/test split and evaluate ──
    print("\n" + "=" * 60)
    print("MODEL TRAINING & EVALUATION")
    print("=" * 60)

    X_train, X_test, y_train, y_test = split_data(df_clean)

    # Train full model on train split for evaluation
    print("\nTraining on 80% split for evaluation...")
    model_eval = train_full_model(X_train, y_train)
    metrics = evaluate_model(model_eval, X_test, y_test, label="Full Model (test set)")
    plot_results(y_test, metrics["predictions"], label="XGBoost (15 features)")
    plot_feature_importance(model_eval, ALL_FEATURES)

    # ── Retrain on full cleaned data for deployment ──
    print("\n" + "=" * 60)
    print("RETRAINING ON FULL CLEANED DATA")
    print("=" * 60)

    model_full = train_full_model(df_clean[ALL_FEATURES], df_clean[TARGET])
    train_pred = model_full.predict(df_clean[ALL_FEATURES])
    train_r2 = r2_score(df_clean[TARGET], train_pred)
    print(f"  Full-data train R2: {train_r2:.6f}")

    # ── Train reduced model on all operational linked data ──
    print("\nTraining reduced model for pre-2019 rows...")
    model_reduced = train_reduced_model(df_linked)

    # ── Hybrid prediction ──
    df_linked = predict_linked(model_full, model_reduced, df_linked)

    # ── Verify ──
    verify_predictions(df_linked)

    # ── Save CSV ──
    print("\n" + "=" * 60)
    print("SAVING")
    print("=" * 60)
    df_linked.to_csv(LINKED_CSV)
    print(f"  Saved {LINKED_CSV}")

    # ── Export models ──
    export_models(model_full, model_reduced)

    elapsed = time.time() - start_total
    print(f"\nTotal runtime: {elapsed:.1f}s")
    print("Done.")


if __name__ == "__main__":
    main()
