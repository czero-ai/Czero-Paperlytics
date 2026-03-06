# =============================================================================
# PART 6: ADVANCED MODEL (FIXED - NO DATA LEAKAGE)
# =============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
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
print("ADVANCED MODEL (FIXED - NO DATA LEAKAGE)")
print("=" * 80)
print(f"XGBoost: {'Yes' if XGB_AVAILABLE else 'No'}")
print(f"LightGBM: {'Yes' if LGB_AVAILABLE else 'No'}")

# =============================================================================
# STEP 1: PREPARE DATA
# =============================================================================
print("\n1. Preparing data...")

sct_target = 'QCS | SCT | Avg'

# Get rows with SCT measurements
sct_data = df_normalized[df_normalized[sct_target].notna()].copy()
sct_data = sct_data.sort_values('DATETIME').reset_index(drop=True)
print(f"   SCT measurements: {len(sct_data):,}")

# =============================================================================
# STEP 2: FEATURE ENGINEERING (NO LEAKAGE)
# =============================================================================
print("\n2. Feature engineering (leak-free)...")

# --- ONLY use prev_SCT (single lag) ---
print("   [a] Previous SCT (single lag only)...")
sct_data['prev_SCT'] = sct_data[sct_target].shift(1)

# --- Time features ---
print("   [b] Time features...")
sct_data['time_gap'] = sct_data['DATETIME'].diff().dt.total_seconds() / 60
sct_data['log_time_gap'] = np.log1p(sct_data['time_gap'].fillna(0))
sct_data['hour'] = sct_data['DATETIME'].dt.hour

# --- Process variables (current values only) ---
print("   [c] Process variables...")
process_vars = [
    'Now_BW', 'machine_speed_drv39', 'rush_drag_current',
    'headbox_stilling_chamber_pressure', 'headbox_static_head',
    'headbox_flow', 'headbox_diff_pressure',
    'pm_dilution_screen_pressure', 'headbox_dilution_pipe_pressure',
    'steam_per_ton', 'refiner1_kwhr'
]
process_vars = [v for v in process_vars if v in sct_data.columns]
print(f"      Available: {len(process_vars)}")

# --- Polynomial features (top 3 only) ---
print("   [d] Polynomial features...")
for feat in ['Now_BW', 'rush_drag_current', 'machine_speed_drv39']:
    if feat in sct_data.columns:
        sct_data[f'{feat}_sq'] = sct_data[feat] ** 2

# --- Interaction features ---
print("   [e] Interaction features...")
if 'Now_BW' in sct_data.columns:
    sct_data['BW_x_speed'] = sct_data['Now_BW'] * sct_data['machine_speed_drv39']
    sct_data['BW_x_rush'] = sct_data['Now_BW'] * sct_data['rush_drag_current']
    sct_data['BW_x_hbp'] = sct_data['Now_BW'] * sct_data['headbox_stilling_chamber_pressure']

# --- Regime indicators ---
print("   [f] Regime indicators...")
bw_med = sct_data['Now_BW'].median()
spd_med = sct_data['machine_speed_drv39'].median()
sct_data['is_heavy_bw'] = (sct_data['Now_BW'] > bw_med).astype(int)
sct_data['is_slow_spd'] = (sct_data['machine_speed_drv39'] < spd_med).astype(int)

gap_75 = sct_data['time_gap'].quantile(0.75)
sct_data['is_long_gap'] = (sct_data['time_gap'] > gap_75).astype(int)

# --- Drop first row (no prev_SCT) ---
sct_data = sct_data.dropna(subset=['prev_SCT'])
print(f"   Final samples: {len(sct_data):,}")

# =============================================================================
# STEP 3: DEFINE FEATURES (EXCLUDE ANY SCT-RELATED EXCEPT prev_SCT)
# =============================================================================
print("\n3. Selecting features...")

exclude = [sct_target, 'DATETIME', 'timestamp']
features = []

for col in sct_data.columns:
    if col in exclude:
        continue
    # Only allow prev_SCT, exclude any other SCT-related
    if 'SCT' in col.upper() and col != 'prev_SCT':
        continue
    if 'QCS' in col.upper():
        continue
    if sct_data[col].dtype in ['float64', 'int64', 'float32', 'int32']:
        features.append(col)

print(f"   Total features: {len(features)}")
print(f"   Features: {features[:10]}...")

# =============================================================================
# STEP 4: TRAIN/TEST SPLIT (TIME-BASED, 80/20)
# =============================================================================
print("\n4. Train/test split...")

split_idx = int(len(sct_data) * 0.8)
train = sct_data.iloc[:split_idx].copy()
test = sct_data.iloc[split_idx:].copy()

print(f"   Train: {len(train):,} ({train['DATETIME'].min()} to {train['DATETIME'].max()})")
print(f"   Test:  {len(test):,} ({test['DATETIME'].min()} to {test['DATETIME'].max()})")

X_train = train[features].copy()
y_train = train[sct_target].copy()
X_test = test[features].copy()
y_test = test[sct_target].copy()

# Handle missing values
for col in X_train.columns:
    med = X_train[col].median()
    X_train[col] = X_train[col].fillna(med)
    X_test[col] = X_test[col].fillna(med)

X_train = X_train.replace([np.inf, -np.inf], 0)
X_test = X_test.replace([np.inf, -np.inf], 0)

# Scale
scaler = StandardScaler()
X_train_sc = scaler.fit_transform(X_train)
X_test_sc = scaler.transform(X_test)

# =============================================================================
# STEP 5: TRAIN MODELS
# =============================================================================
print("\n5. Training models...")

results = []

# --- Baseline ---
print("   [a] Baseline (prev_SCT only)...")
base_pred_train = train['prev_SCT'].values
base_pred_test = test['prev_SCT'].values
base_r2_train = r2_score(y_train, base_pred_train)
base_r2_test = r2_score(y_test, base_pred_test)
base_rmse = np.sqrt(mean_squared_error(y_test, base_pred_test))
results.append({
    'Model': 'Baseline (prev_SCT)',
    'Train_R2': base_r2_train,
    'Test_R2': base_r2_test,
    'RMSE': base_rmse,
    'Overfit': base_r2_train - base_r2_test
})
print(f"       Train R2: {base_r2_train:.4f}, Test R2: {base_r2_test:.4f}")

# --- Random Forest ---
print("   [b] Random Forest...")
rf = RandomForestRegressor(
    n_estimators=200, max_depth=10, min_samples_split=10,
    min_samples_leaf=5, random_state=42, n_jobs=-1
)
rf.fit(X_train_sc, y_train)
rf_pred_train = rf.predict(X_train_sc)
rf_pred_test = rf.predict(X_test_sc)
rf_r2_train = r2_score(y_train, rf_pred_train)
rf_r2_test = r2_score(y_test, rf_pred_test)
rf_rmse = np.sqrt(mean_squared_error(y_test, rf_pred_test))
results.append({
    'Model': 'Random Forest',
    'Train_R2': rf_r2_train,
    'Test_R2': rf_r2_test,
    'RMSE': rf_rmse,
    'Overfit': rf_r2_train - rf_r2_test
})
print(f"       Train R2: {rf_r2_train:.4f}, Test R2: {rf_r2_test:.4f}, Overfit: {rf_r2_train - rf_r2_test:.4f}")

# --- Gradient Boosting ---
print("   [c] Gradient Boosting...")
gb = GradientBoostingRegressor(
    n_estimators=200, max_depth=5, learning_rate=0.05,
    subsample=0.8, min_samples_split=10, random_state=42
)
gb.fit(X_train_sc, y_train)
gb_pred_train = gb.predict(X_train_sc)
gb_pred_test = gb.predict(X_test_sc)
gb_r2_train = r2_score(y_train, gb_pred_train)
gb_r2_test = r2_score(y_test, gb_pred_test)
gb_rmse = np.sqrt(mean_squared_error(y_test, gb_pred_test))
results.append({
    'Model': 'Gradient Boosting',
    'Train_R2': gb_r2_train,
    'Test_R2': gb_r2_test,
    'RMSE': gb_rmse,
    'Overfit': gb_r2_train - gb_r2_test
})
print(f"       Train R2: {gb_r2_train:.4f}, Test R2: {gb_r2_test:.4f}, Overfit: {gb_r2_train - gb_r2_test:.4f}")

# --- XGBoost ---
if XGB_AVAILABLE:
    print("   [d] XGBoost...")
    xgb_model = xgb.XGBRegressor(
        n_estimators=300, max_depth=5, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        reg_alpha=0.5, reg_lambda=1.0,
        random_state=42, n_jobs=-1
    )
    xgb_model.fit(X_train_sc, y_train, eval_set=[(X_test_sc, y_test)], verbose=False)
    xgb_pred_train = xgb_model.predict(X_train_sc)
    xgb_pred_test = xgb_model.predict(X_test_sc)
    xgb_r2_train = r2_score(y_train, xgb_pred_train)
    xgb_r2_test = r2_score(y_test, xgb_pred_test)
    xgb_rmse = np.sqrt(mean_squared_error(y_test, xgb_pred_test))
    results.append({
        'Model': 'XGBoost',
        'Train_R2': xgb_r2_train,
        'Test_R2': xgb_r2_test,
        'RMSE': xgb_rmse,
        'Overfit': xgb_r2_train - xgb_r2_test
    })
    print(f"       Train R2: {xgb_r2_train:.4f}, Test R2: {xgb_r2_test:.4f}, Overfit: {xgb_r2_train - xgb_r2_test:.4f}")

# --- LightGBM ---
if LGB_AVAILABLE:
    print("   [e] LightGBM...")
    lgb_model = lgb.LGBMRegressor(
        n_estimators=300, max_depth=5, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        reg_alpha=0.5, reg_lambda=1.0,
        random_state=42, n_jobs=-1, verbose=-1
    )
    lgb_model.fit(X_train_sc, y_train)
    lgb_pred_train = lgb_model.predict(X_train_sc)
    lgb_pred_test = lgb_model.predict(X_test_sc)
    lgb_r2_train = r2_score(y_train, lgb_pred_train)
    lgb_r2_test = r2_score(y_test, lgb_pred_test)
    lgb_rmse = np.sqrt(mean_squared_error(y_test, lgb_pred_test))
    results.append({
        'Model': 'LightGBM',
        'Train_R2': lgb_r2_train,
        'Test_R2': lgb_r2_test,
        'RMSE': lgb_rmse,
        'Overfit': lgb_r2_train - lgb_r2_test
    })
    print(f"       Train R2: {lgb_r2_train:.4f}, Test R2: {lgb_r2_test:.4f}, Overfit: {lgb_r2_train - lgb_r2_test:.4f}")

# =============================================================================
# STEP 6: RESULTS
# =============================================================================
print("\n" + "=" * 80)
print("RESULTS (sorted by Test R2)")
print("=" * 80)

results_df = pd.DataFrame(results).sort_values('Test_R2', ascending=False)
print(results_df.to_string(index=False))

best = results_df.iloc[0]
print(f"\nBEST: {best['Model']}")
print(f"  Train R2: {best['Train_R2']:.4f}")
print(f"  Test R2:  {best['Test_R2']:.4f}")
print(f"  RMSE:     {best['RMSE']:.4f}")
print(f"  Overfit:  {best['Overfit']:.4f}")

# Check for overfitting
if best['Overfit'] > 0.1:
    print("\n  WARNING: Model may be overfitting (Train-Test gap > 0.1)")
elif best['Overfit'] < 0.05:
    print("\n  GOOD: Model generalizes well (Train-Test gap < 0.05)")

# =============================================================================
# STEP 7: FEATURE IMPORTANCE
# =============================================================================
print("\n" + "=" * 80)
print("FEATURE IMPORTANCE (Random Forest)")
print("=" * 80)

importance_df = pd.DataFrame({
    'Feature': features,
    'Importance': rf.feature_importances_
}).sort_values('Importance', ascending=False)

print(importance_df.head(15).to_string(index=False))

# =============================================================================
# STEP 8: SAVE MODEL
# =============================================================================
print("\n" + "=" * 80)
print("SAVING MODEL")
print("=" * 80)

# Select best model
if best['Model'] == 'XGBoost' and XGB_AVAILABLE:
    model_to_save = xgb_model
    best_pred = xgb_pred_test
elif best['Model'] == 'LightGBM' and LGB_AVAILABLE:
    model_to_save = lgb_model
    best_pred = lgb_pred_test
elif best['Model'] == 'Gradient Boosting':
    model_to_save = gb
    best_pred = gb_pred_test
else:
    model_to_save = rf
    best_pred = rf_pred_test

joblib.dump(model_to_save, '/home/madhusoodhantg/Documents/Czero/sct_model_v3.joblib')
joblib.dump(scaler, '/home/madhusoodhantg/Documents/Czero/sct_scaler_v3.joblib')

with open('/home/madhusoodhantg/Documents/Czero/sct_features_v3.txt', 'w') as f:
    f.write(f"# Model: {best['Model']}\n")
    f.write(f"# Train R2: {best['Train_R2']:.4f}\n")
    f.write(f"# Test R2: {best['Test_R2']:.4f}\n")
    f.write(f"# RMSE: {best['RMSE']:.4f}\n\n")
    for feat in features:
        f.write(f"{feat}\n")

results_df.to_csv('/home/madhusoodhantg/Documents/Czero/sct_model_v3_results.csv', index=False)

print("Saved: sct_model_v3.joblib")
print("Saved: sct_scaler_v3.joblib")
print("Saved: sct_features_v3.txt")
print("Saved: sct_model_v3_results.csv")

# =============================================================================
# STEP 9: VISUALIZATION
# =============================================================================
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Actual vs Predicted
ax1 = axes[0, 0]
ax1.scatter(y_test, best_pred, alpha=0.4, s=15)
ax1.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2)
ax1.set_xlabel('Actual SCT (lbs)')
ax1.set_ylabel('Predicted SCT (lbs)')
ax1.set_title(f"Actual vs Predicted\nTest R2={best['Test_R2']:.4f}")
ax1.grid(True, alpha=0.3)

# Error distribution
ax2 = axes[0, 1]
errors = best_pred - y_test.values
ax2.hist(errors, bins=50, edgecolor='black', alpha=0.7)
ax2.axvline(0, color='r', linestyle='--', lw=2)
ax2.set_xlabel('Prediction Error (lbs)')
ax2.set_title(f'Error Distribution\nMean={errors.mean():.3f}, Std={errors.std():.3f}')

# Train vs Test R2 comparison
ax3 = axes[1, 0]
models = results_df['Model'].values
x = np.arange(len(models))
width = 0.35
bars1 = ax3.bar(x - width/2, results_df['Train_R2'], width, label='Train R2', color='blue', alpha=0.7)
bars2 = ax3.bar(x + width/2, results_df['Test_R2'], width, label='Test R2', color='green', alpha=0.7)
ax3.axhline(0.84, color='red', linestyle='--', label='Target (0.84)')
ax3.set_ylabel('R2 Score')
ax3.set_title('Train vs Test R2 (Check Overfitting)')
ax3.set_xticks(x)
ax3.set_xticklabels(models, rotation=45, ha='right')
ax3.legend()
ax3.set_ylim(0, 1)

# Time series
ax4 = axes[1, 1]
n = min(200, len(y_test))
ax4.plot(range(n), y_test.iloc[:n].values, label='Actual', alpha=0.8)
ax4.plot(range(n), best_pred[:n], label='Predicted', alpha=0.8)
ax4.set_xlabel('Sample')
ax4.set_ylabel('SCT (lbs)')
ax4.set_title('Time Series Comparison (First 200 Test Samples)')
ax4.legend()
ax4.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/madhusoodhantg/Documents/Czero/sct_model_v3_plot.png', dpi=150)
plt.show()
print("\nSaved: sct_model_v3_plot.png")

# =============================================================================
# STEP 10: SIDE-BY-SIDE COMPARISON
# =============================================================================
print("\n" + "=" * 80)
print("SIDE-BY-SIDE COMPARISON (20 samples)")
print("=" * 80)

comparison = pd.DataFrame({
    'Actual': y_test.values[:20],
    'Predicted': best_pred[:20],
    'Error': best_pred[:20] - y_test.values[:20],
    'prev_SCT': test['prev_SCT'].values[:20]
})
print(comparison.round(2).to_string(index=False))

# =============================================================================
# FINAL SUMMARY
# =============================================================================
print("\n" + "=" * 80)
print("FINAL SUMMARY")
print("=" * 80)
print(f"""
Baseline (prev_SCT only): Test R2 = {base_r2_test:.4f}
Best Model ({best['Model']}):
  - Train R2: {best['Train_R2']:.4f}
  - Test R2:  {best['Test_R2']:.4f}
  - RMSE:     {best['RMSE']:.4f} lbs
  - Overfit:  {best['Overfit']:.4f}

Target: R2 = 0.84
Gap:    {(0.84 - best['Test_R2']) * 100:.1f} percentage points

Improvement over baseline: {((best['Test_R2'] - base_r2_test) / base_r2_test * 100):.1f}%
""")
