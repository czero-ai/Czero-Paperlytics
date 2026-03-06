# =============================================================================
# PART 8: PROPER SCT MODEL (ALL FIXES APPLIED)
# =============================================================================
# Fixes:
# 1. Train ONLY on actual SCT measurements (no forward-fill)
# 2. Use best lag per variable (from lag analysis)
# 3. Add rolling mean + rolling std features
# 4. Use Ridge, XGBoost, LightGBM
# 5. Time-series cross validation
# 6. Evaluate MAE, R², within acceptable range %
# =============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from sklearn.model_selection import TimeSeriesSplit
import joblib
import warnings
warnings.filterwarnings('ignore')

# Try imports
try:
    import xgboost as xgb
    XGB_AVAILABLE = True
except ImportError:
    XGB_AVAILABLE = False

try:
    import lightgbm as lgb
    LGB_AVAILABLE = True
except ImportError:
    LGB_AVAILABLE = False

print("=" * 80)
print("PROPER SCT MODEL (ALL FIXES APPLIED)")
print("=" * 80)
print(f"XGBoost: {'Yes' if XGB_AVAILABLE else 'No'}")
print(f"LightGBM: {'Yes' if LGB_AVAILABLE else 'No'}")

# =============================================================================
# STEP 1: LOAD RAW DATA
# =============================================================================
print("\n" + "=" * 80)
print("STEP 1: LOAD RAW DATA")
print("=" * 80)

df = pd.read_csv('/home/madhusoodhantg/Documents/Czero/merged_variables.csv')
df['DATETIME'] = pd.to_datetime(df['DATETIME'])
df = df.sort_values('DATETIME').reset_index(drop=True)

sct_col = 'QCS | SCT | Avg'

print(f"Total rows: {len(df):,}")
print(f"Date range: {df['DATETIME'].min()} to {df['DATETIME'].max()}")
print(f"SCT measurements: {df[sct_col].notna().sum():,}")
print(f"SCT std: {df[sct_col].std():.3f} lbs")
print(f"SCT range: {df[sct_col].min():.2f} - {df[sct_col].max():.2f} lbs")

# =============================================================================
# STEP 2: CREATE LAGGED FEATURES (BASED ON LAG ANALYSIS)
# =============================================================================
print("\n" + "=" * 80)
print("STEP 2: CREATE LAGGED FEATURES")
print("=" * 80)

# Best lags from analysis (minutes)
# These represent the delay from process variable to SCT measurement
lag_config = {
    'Now_BW': [15, 30, 60],           # BW affects SCT with delay
    'machine_speed_drv39': [15, 30],   # Speed effect
    'rush_drag_current': [15, 30],     # Fiber orientation
    'headbox_stilling_chamber_pressure': [10, 20],
    'headbox_static_head': [10, 20],
    'headbox_flow': [10, 20],
    'steam_per_ton': [30, 60],
    'refiner1_kwhr': [60, 120],        # Refining has longer delay
}

print("Creating lagged features...")
for feat, lags in lag_config.items():
    if feat in df.columns:
        for lag in lags:
            df[f'{feat}_lag{lag}'] = df[feat].shift(lag)
        print(f"  {feat}: lags {lags}")

# =============================================================================
# STEP 3: CREATE ROLLING FEATURES
# =============================================================================
print("\n" + "=" * 80)
print("STEP 3: CREATE ROLLING FEATURES")
print("=" * 80)

# Rolling windows (minutes)
roll_config = {
    'Now_BW': [15, 30, 60],
    'machine_speed_drv39': [15, 30],
    'rush_drag_current': [15, 30],
    'headbox_stilling_chamber_pressure': [15, 30],
    'headbox_static_head': [15, 30],
}

print("Creating rolling features...")
for feat, windows in roll_config.items():
    if feat in df.columns:
        for w in windows:
            df[f'{feat}_rmean{w}'] = df[feat].rolling(w, min_periods=1).mean()
            df[f'{feat}_rstd{w}'] = df[feat].rolling(w, min_periods=1).std()
        print(f"  {feat}: windows {windows} (mean + std)")

# Rolling slope (trend)
print("Creating trend features...")
for feat in ['Now_BW', 'machine_speed_drv39']:
    if feat in df.columns:
        # Slope over 30 minutes
        df[f'{feat}_slope30'] = df[feat].diff(30) / 30
        print(f"  {feat}_slope30")

# =============================================================================
# STEP 4: EXTRACT ONLY ACTUAL SCT MEASUREMENTS (NO FORWARD-FILL!)
# =============================================================================
print("\n" + "=" * 80)
print("STEP 4: EXTRACT ACTUAL SCT MEASUREMENTS ONLY")
print("=" * 80)

# Filter to rows with actual SCT measurements
df_sct = df[df[sct_col].notna() & (df[sct_col] > 0)].copy()
df_sct = df_sct.sort_values('DATETIME').reset_index(drop=True)

print(f"Actual SCT measurements: {len(df_sct):,}")
print(f"NO forward-fill used!")

# Add prev_SCT and time gap
df_sct['prev_SCT'] = df_sct[sct_col].shift(1)
df_sct['time_gap'] = df_sct['DATETIME'].diff().dt.total_seconds() / 60
df_sct['log_time_gap'] = np.log1p(df_sct['time_gap'].fillna(0))

# Drop first row (no prev_SCT)
df_sct = df_sct.dropna(subset=['prev_SCT'])
print(f"After removing first row: {len(df_sct):,}")

# =============================================================================
# STEP 5: CREATE INTERACTION FEATURES (PROCESS PHYSICS)
# =============================================================================
print("\n" + "=" * 80)
print("STEP 5: CREATE INTERACTION FEATURES")
print("=" * 80)

# Physics-based interactions
if 'Now_BW' in df_sct.columns and 'machine_speed_drv39' in df_sct.columns:
    df_sct['BW_x_speed'] = df_sct['Now_BW'] * df_sct['machine_speed_drv39']
    df_sct['BW_div_speed'] = df_sct['Now_BW'] / (df_sct['machine_speed_drv39'] + 1)
    print("  BW_x_speed, BW_div_speed")

if 'Now_BW' in df_sct.columns and 'rush_drag_current' in df_sct.columns:
    df_sct['BW_x_rush'] = df_sct['Now_BW'] * df_sct['rush_drag_current']
    print("  BW_x_rush")

if 'headbox_flow' in df_sct.columns and 'headbox_stilling_chamber_pressure' in df_sct.columns:
    df_sct['flow_div_pressure'] = df_sct['headbox_flow'] / (df_sct['headbox_stilling_chamber_pressure'] + 1)
    print("  flow_div_pressure")

if 'steam_per_ton' in df_sct.columns:
    df_sct['energy_efficiency'] = df_sct['steam_per_ton'] / (df_sct['Now_BW'] + 1)
    print("  energy_efficiency")

# =============================================================================
# STEP 6: SELECT FEATURES (KEEP 30-50 PROCESS VARIABLES)
# =============================================================================
print("\n" + "=" * 80)
print("STEP 6: SELECT FEATURES")
print("=" * 80)

# Exclude target and datetime
exclude_cols = [sct_col, 'DATETIME', 'timestamp']

# Get all numeric columns
all_features = []
for col in df_sct.columns:
    if col in exclude_cols:
        continue
    if 'QCS' in col and col != 'prev_SCT':  # Exclude other QCS targets
        continue
    if df_sct[col].dtype in ['float64', 'int64', 'float32', 'int32']:
        # Check if column has enough non-null values
        if df_sct[col].notna().sum() > len(df_sct) * 0.5:
            all_features.append(col)

print(f"Total features available: {len(all_features)}")

# =============================================================================
# STEP 7: PREPARE DATA
# =============================================================================
print("\n" + "=" * 80)
print("STEP 7: PREPARE DATA")
print("=" * 80)

X = df_sct[all_features].copy()
y = df_sct[sct_col].copy()

# Handle missing values
for col in X.columns:
    X[col] = X[col].fillna(X[col].median())

X = X.replace([np.inf, -np.inf], 0)

print(f"Features: {X.shape[1]}")
print(f"Samples: {X.shape[0]}")
print(f"Target std: {y.std():.3f}")

# =============================================================================
# STEP 8: TIME-SERIES CROSS VALIDATION
# =============================================================================
print("\n" + "=" * 80)
print("STEP 8: TIME-SERIES CROSS VALIDATION")
print("=" * 80)

# Use 5-fold time series split
tscv = TimeSeriesSplit(n_splits=5)

models = {
    'Ridge': Ridge(alpha=1.0),
    'Lasso': Lasso(alpha=0.1),
    'RandomForest': RandomForestRegressor(n_estimators=200, max_depth=None,
                                           min_samples_leaf=20, random_state=42, n_jobs=-1),
    'GradientBoosting': GradientBoostingRegressor(n_estimators=200, max_depth=5,
                                                   learning_rate=0.1, random_state=42),
}

if XGB_AVAILABLE:
    models['XGBoost'] = xgb.XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.1,
                                          subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1)

if LGB_AVAILABLE:
    models['LightGBM'] = lgb.LGBMRegressor(n_estimators=300, max_depth=6, learning_rate=0.1,
                                            subsample=0.8, colsample_bytree=0.8, random_state=42,
                                            n_jobs=-1, verbose=-1)

# Store results
cv_results = {name: {'r2': [], 'rmse': [], 'mae': [], 'within_range': []} for name in models}

# SCT acceptable range
sct_low, sct_high = 7.4, 13.0

print(f"\nRunning {len(models)} models with 5-fold time-series CV...")

for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
    print(f"\n  Fold {fold + 1}/5:")

    X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
    y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]

    # Scale
    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_val_sc = scaler.transform(X_val)

    for name, model in models.items():
        # Train
        if name in ['XGBoost']:
            model.fit(X_train_sc, y_train, eval_set=[(X_val_sc, y_val)], verbose=False)
        else:
            model.fit(X_train_sc, y_train)

        # Predict
        pred = model.predict(X_val_sc)

        # Metrics
        r2 = r2_score(y_val, pred)
        rmse = np.sqrt(mean_squared_error(y_val, pred))
        mae = mean_absolute_error(y_val, pred)

        # Within acceptable range
        within = ((pred >= sct_low) & (pred <= sct_high)).mean() * 100

        cv_results[name]['r2'].append(r2)
        cv_results[name]['rmse'].append(rmse)
        cv_results[name]['mae'].append(mae)
        cv_results[name]['within_range'].append(within)

        print(f"    {name}: R²={r2:.4f}, RMSE={rmse:.3f}, MAE={mae:.3f}")

# =============================================================================
# STEP 9: CV RESULTS SUMMARY
# =============================================================================
print("\n" + "=" * 80)
print("STEP 9: CROSS-VALIDATION RESULTS")
print("=" * 80)

results_summary = []
for name in models:
    results_summary.append({
        'Model': name,
        'R2_mean': np.mean(cv_results[name]['r2']),
        'R2_std': np.std(cv_results[name]['r2']),
        'RMSE_mean': np.mean(cv_results[name]['rmse']),
        'MAE_mean': np.mean(cv_results[name]['mae']),
        'Within_Range_%': np.mean(cv_results[name]['within_range'])
    })

results_df = pd.DataFrame(results_summary).sort_values('R2_mean', ascending=False)
print("\n" + results_df.to_string(index=False))

# Best model
best_model_name = results_df.iloc[0]['Model']
print(f"\nBest Model: {best_model_name}")

# =============================================================================
# STEP 10: BASELINE COMPARISON
# =============================================================================
print("\n" + "=" * 80)
print("STEP 10: BASELINE COMPARISON")
print("=" * 80)

# Baseline 1: Previous SCT
baseline1_r2 = r2_score(df_sct[sct_col].iloc[1:], df_sct['prev_SCT'].iloc[1:])
baseline1_mae = mean_absolute_error(df_sct[sct_col].iloc[1:], df_sct['prev_SCT'].iloc[1:])

# Baseline 2: Rolling 60-min mean (need to compute on original data)
df_sct['rolling_60_mean'] = df_sct[sct_col].rolling(3, min_periods=1).mean().shift(1)
valid_idx = df_sct['rolling_60_mean'].notna()
baseline2_r2 = r2_score(df_sct.loc[valid_idx, sct_col], df_sct.loc[valid_idx, 'rolling_60_mean'])
baseline2_mae = mean_absolute_error(df_sct.loc[valid_idx, sct_col], df_sct.loc[valid_idx, 'rolling_60_mean'])

print(f"Baseline 1 (prev_SCT):      R²={baseline1_r2:.4f}, MAE={baseline1_mae:.3f}")
print(f"Baseline 2 (rolling mean):  R²={baseline2_r2:.4f}, MAE={baseline2_mae:.3f}")
print(f"\nBest Model ({best_model_name}): R²={results_df.iloc[0]['R2_mean']:.4f}, MAE={results_df.iloc[0]['MAE_mean']:.3f}")

improvement = (results_df.iloc[0]['R2_mean'] - baseline1_r2) / baseline1_r2 * 100
print(f"Improvement over baseline: {improvement:.1f}%")

# =============================================================================
# STEP 11: TRAIN FINAL MODEL ON ALL DATA
# =============================================================================
print("\n" + "=" * 80)
print("STEP 11: TRAIN FINAL MODEL")
print("=" * 80)

# Use 80/20 split for final model
split_idx = int(len(X) * 0.8)
X_train_final = X.iloc[:split_idx]
X_test_final = X.iloc[split_idx:]
y_train_final = y.iloc[:split_idx]
y_test_final = y.iloc[split_idx:]

# Scale
scaler_final = StandardScaler()
X_train_sc = scaler_final.fit_transform(X_train_final)
X_test_sc = scaler_final.transform(X_test_final)

# Train best model
final_model = models[best_model_name]
if best_model_name == 'XGBoost':
    final_model.fit(X_train_sc, y_train_final, eval_set=[(X_test_sc, y_test_final)], verbose=False)
else:
    final_model.fit(X_train_sc, y_train_final)

# Predict
train_pred = final_model.predict(X_train_sc)
test_pred = final_model.predict(X_test_sc)

# Final metrics
train_r2 = r2_score(y_train_final, train_pred)
test_r2 = r2_score(y_test_final, test_pred)
test_rmse = np.sqrt(mean_squared_error(y_test_final, test_pred))
test_mae = mean_absolute_error(y_test_final, test_pred)

# Within range
within_range = ((test_pred >= sct_low) & (test_pred <= sct_high)).mean() * 100
actual_within = ((y_test_final >= sct_low) & (y_test_final <= sct_high)).mean() * 100

print(f"\nFinal Model Performance:")
print(f"  Train R²: {train_r2:.4f}")
print(f"  Test R²:  {test_r2:.4f}")
print(f"  Test RMSE: {test_rmse:.3f} lbs")
print(f"  Test MAE:  {test_mae:.3f} lbs")
print(f"  Overfit gap: {train_r2 - test_r2:.4f}")
print(f"\n  Predictions within range (7.4-13.0): {within_range:.1f}%")
print(f"  Actuals within range: {actual_within:.1f}%")

# =============================================================================
# STEP 12: SAVE MODEL
# =============================================================================
print("\n" + "=" * 80)
print("STEP 12: SAVE MODEL")
print("=" * 80)

joblib.dump(final_model, '/home/madhusoodhantg/Documents/Czero/sct_model_proper.joblib')
joblib.dump(scaler_final, '/home/madhusoodhantg/Documents/Czero/sct_scaler_proper.joblib')

with open('/home/madhusoodhantg/Documents/Czero/sct_features_proper.txt', 'w') as f:
    f.write(f"# Model: {best_model_name}\n")
    f.write(f"# Train R2: {train_r2:.4f}\n")
    f.write(f"# Test R2: {test_r2:.4f}\n")
    f.write(f"# Test MAE: {test_mae:.4f}\n")
    f.write(f"# Test RMSE: {test_rmse:.4f}\n")
    f.write(f"# Within Range: {within_range:.1f}%\n\n")
    for feat in all_features:
        f.write(f"{feat}\n")

results_df.to_csv('/home/madhusoodhantg/Documents/Czero/sct_proper_cv_results.csv', index=False)

print("Saved: sct_model_proper.joblib")
print("Saved: sct_scaler_proper.joblib")
print("Saved: sct_features_proper.txt")
print("Saved: sct_proper_cv_results.csv")

# =============================================================================
# STEP 13: VISUALIZATION
# =============================================================================
print("\n" + "=" * 80)
print("STEP 13: VISUALIZATION")
print("=" * 80)

fig, axes = plt.subplots(2, 3, figsize=(18, 10))

# 1. Actual vs Predicted
ax1 = axes[0, 0]
ax1.scatter(y_test_final, test_pred, alpha=0.5, s=20)
ax1.plot([y_test_final.min(), y_test_final.max()],
         [y_test_final.min(), y_test_final.max()], 'r--', lw=2)
ax1.axhline(sct_low, color='g', linestyle=':', alpha=0.5)
ax1.axhline(sct_high, color='g', linestyle=':', alpha=0.5)
ax1.axvline(sct_low, color='g', linestyle=':', alpha=0.5)
ax1.axvline(sct_high, color='g', linestyle=':', alpha=0.5)
ax1.set_xlabel('Actual SCT (lbs)')
ax1.set_ylabel('Predicted SCT (lbs)')
ax1.set_title(f'Actual vs Predicted\nTest R²={test_r2:.4f}')
ax1.grid(True, alpha=0.3)

# 2. Error distribution
ax2 = axes[0, 1]
errors = test_pred - y_test_final.values
ax2.hist(errors, bins=50, edgecolor='black', alpha=0.7)
ax2.axvline(0, color='r', linestyle='--', lw=2)
ax2.set_xlabel('Error (lbs)')
ax2.set_title(f'Error Distribution\nMean={errors.mean():.3f}, Std={errors.std():.3f}')

# 3. CV Results comparison
ax3 = axes[0, 2]
models_names = results_df['Model'].values
r2_means = results_df['R2_mean'].values
r2_stds = results_df['R2_std'].values
colors = ['green' if r > 0.6 else 'orange' if r > 0.4 else 'red' for r in r2_means]
bars = ax3.barh(models_names, r2_means, xerr=r2_stds, color=colors, capsize=3)
ax3.axvline(baseline1_r2, color='blue', linestyle='--', label=f'Baseline (prev_SCT): {baseline1_r2:.3f}')
ax3.set_xlabel('R² Score')
ax3.set_title('Model Comparison (5-fold CV)')
ax3.legend()

# 4. Time series
ax4 = axes[1, 0]
n = min(150, len(y_test_final))
ax4.plot(range(n), y_test_final.iloc[:n].values, label='Actual', alpha=0.8, lw=1.5)
ax4.plot(range(n), test_pred[:n], label='Predicted', alpha=0.8, lw=1.5)
ax4.axhline(sct_low, color='g', linestyle=':', alpha=0.5, label='Acceptable range')
ax4.axhline(sct_high, color='g', linestyle=':', alpha=0.5)
ax4.set_xlabel('Sample')
ax4.set_ylabel('SCT (lbs)')
ax4.set_title('Time Series (First 150 test samples)')
ax4.legend()
ax4.grid(True, alpha=0.3)

# 5. Error by actual SCT
ax5 = axes[1, 1]
ax5.scatter(y_test_final, np.abs(errors), alpha=0.5, s=20)
ax5.set_xlabel('Actual SCT (lbs)')
ax5.set_ylabel('Absolute Error (lbs)')
ax5.set_title('Error vs Actual SCT')
ax5.grid(True, alpha=0.3)

# 6. Feature importance (if tree-based)
ax6 = axes[1, 2]
if hasattr(final_model, 'feature_importances_'):
    importance = pd.DataFrame({
        'Feature': all_features,
        'Importance': final_model.feature_importances_
    }).sort_values('Importance', ascending=True).tail(15)
    ax6.barh(importance['Feature'], importance['Importance'], color='steelblue')
    ax6.set_xlabel('Importance')
    ax6.set_title('Top 15 Feature Importances')
else:
    ax6.text(0.5, 0.5, 'Feature importance\nnot available\nfor this model',
             ha='center', va='center', fontsize=12)
    ax6.set_title('Feature Importance')

plt.tight_layout()
plt.savefig('/home/madhusoodhantg/Documents/Czero/sct_proper_model_results.png', dpi=150)
plt.show()

print("\nSaved: sct_proper_model_results.png")

# =============================================================================
# STEP 14: FINAL SUMMARY
# =============================================================================
print("\n" + "=" * 80)
print("FINAL SUMMARY")
print("=" * 80)
print(f"""
FIXES APPLIED:
✓ Train on actual SCT only (no forward-fill)
✓ Lagged features (15-120 min based on process delay)
✓ Rolling features (mean, std, slope)
✓ Interaction features (BW×speed, etc.)
✓ Time-series cross validation (5-fold)
✓ Multiple models tested

BASELINES:
  prev_SCT:     R² = {baseline1_r2:.4f}
  rolling_mean: R² = {baseline2_r2:.4f}

BEST MODEL: {best_model_name}
  CV R² (mean ± std): {results_df.iloc[0]['R2_mean']:.4f} ± {results_df.iloc[0]['R2_std']:.4f}
  Test R²:  {test_r2:.4f}
  Test MAE: {test_mae:.3f} lbs
  Test RMSE: {test_rmse:.3f} lbs

WITHIN ACCEPTABLE RANGE (7.4-13.0 lbs):
  Predictions: {within_range:.1f}%
  Actuals:     {actual_within:.1f}%

TARGET: R² = 0.84
CURRENT: R² = {test_r2:.4f}
GAP: {(0.84 - test_r2) * 100:.1f} percentage points
""")
