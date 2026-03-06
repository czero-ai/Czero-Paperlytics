# =============================================================================
# PART 6: ADVANCED MODEL IMPROVEMENTS
# Goal: Improve R² from 0.65 to 0.84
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

# Try to import XGBoost and LightGBM
try:
    import xgboost as xgb
    XGB_AVAILABLE = True
    print("XGBoost available: Yes")
except ImportError:
    XGB_AVAILABLE = False
    print("XGBoost available: No (pip install xgboost)")

try:
    import lightgbm as lgb
    LGB_AVAILABLE = True
    print("LightGBM available: Yes")
except ImportError:
    LGB_AVAILABLE = False
    print("LightGBM available: No (pip install lightgbm)")

print("=" * 80)
print("ADVANCED MODEL IMPROVEMENTS")
print("=" * 80)

# =============================================================================
# STEP 1: PREPARE BASE DATA
# =============================================================================
print("\n1. Preparing base data...")

sct_target = 'QCS | SCT | Avg'

# Get SCT measurements from df_normalized
sct_data = df_normalized[df_normalized[sct_target].notna()].copy()
sct_data = sct_data.reset_index(drop=True)
print(f"   Total SCT measurements: {len(sct_data):,}")

# =============================================================================
# STEP 2: COMPREHENSIVE FEATURE ENGINEERING
# =============================================================================
print("\n2. Comprehensive feature engineering...")

# --- 2a. Basic temporal features ---
print("   [2a] Basic temporal features...")
sct_data['prev_SCT'] = sct_data[sct_target].shift(1)
sct_data['time_since_last'] = sct_data['DATETIME'].diff().dt.total_seconds() / 60
sct_data['log_time_gap'] = np.log1p(sct_data['time_since_last'].fillna(0))

# --- 2b. POLYNOMIAL FEATURES for HIGH-MI variables ---
print("   [2b] Polynomial features (high MI variables)...")

poly_features = ['Now_BW', 'rush_drag_current', 'second_press_draw',
                 'first_press_draw_fpm', 'headbox_static_head']

for feat in poly_features:
    if feat in sct_data.columns:
        sct_data[f'{feat}_sq'] = sct_data[feat] ** 2
        sct_data[f'{feat}_cb'] = sct_data[feat] ** 3
        print(f"      Created {feat}_sq, {feat}_cb")

# --- 2c. HIDDEN GEM FEATURES (high partial correlation) ---
print("   [2c] Hidden gem features...")

hidden_gems = ['tappi_drying_rate', 'primary_reverse_cleaners_flow',
               'steam_per_ton', 'heat_recovery_temp', 'headbox_flow',
               'dilution_header_flow_ratio', 'refiner1_kwhr']

available_gems = [f for f in hidden_gems if f in sct_data.columns]
print(f"      Available: {len(available_gems)} of {len(hidden_gems)}")

for gem in available_gems:
    sct_data[f'{gem}_x_BW'] = sct_data[gem] * sct_data['Now_BW']
    sct_data[f'{gem}_x_spd'] = sct_data[gem] * sct_data['machine_speed_drv39']

# --- 2d. ROLLING FEATURES ---
print("   [2d] Rolling features...")

df_temp = df_normalized.copy()

rolling_config = {
    'Now_BW': [60, 120],
    'machine_speed_drv39': [15, 30],
    'rush_drag_current': [15, 30],
    'headbox_stilling_chamber_pressure': [5, 15],
    'headbox_static_head': [30, 60]
}

for feat, windows in rolling_config.items():
    if feat in df_temp.columns:
        for w in windows:
            df_temp[f'{feat}_rm{w}'] = df_temp[feat].rolling(w, min_periods=1).mean()
            df_temp[f'{feat}_rs{w}'] = df_temp[feat].rolling(w, min_periods=1).std()

sct_indices = df_normalized[df_normalized[sct_target].notna()].index
for col in df_temp.columns:
    if ('_rm' in col or '_rs' in col) and col not in sct_data.columns:
        sct_data[col] = df_temp.loc[sct_indices, col].values

# --- 2e. INTERACTION FEATURES ---
print("   [2e] Interaction features...")

if 'Now_BW' in sct_data.columns:
    sct_data['BW_x_spd'] = sct_data['Now_BW'] * sct_data['machine_speed_drv39']
    sct_data['BW_x_hbp'] = sct_data['Now_BW'] * sct_data['headbox_stilling_chamber_pressure']
    sct_data['BW_x_rd'] = sct_data['Now_BW'] * sct_data['rush_drag_current']
    sct_data['BW_x_hsh'] = sct_data['Now_BW'] * sct_data['headbox_static_head']
    sct_data['spd_x_rd'] = sct_data['machine_speed_drv39'] * sct_data['rush_drag_current']
    sct_data['BW_spd_ratio'] = sct_data['Now_BW'] / (sct_data['machine_speed_drv39'] + 1)

# --- 2f. REGIME FEATURES ---
print("   [2f] Regime features...")

bw_med = sct_data['Now_BW'].median()
bw_75 = sct_data['Now_BW'].quantile(0.75)
spd_med = sct_data['machine_speed_drv39'].median()
spd_25 = sct_data['machine_speed_drv39'].quantile(0.25)

sct_data['is_heavy_bw'] = (sct_data['Now_BW'] > bw_med).astype(int)
sct_data['is_vheavy_bw'] = (sct_data['Now_BW'] > bw_75).astype(int)
sct_data['is_slow_spd'] = (sct_data['machine_speed_drv39'] < spd_med).astype(int)
sct_data['is_vslow_spd'] = (sct_data['machine_speed_drv39'] < spd_25).astype(int)
sct_data['regime_hs'] = ((sct_data['Now_BW'] > bw_med) &
                          (sct_data['machine_speed_drv39'] < spd_med)).astype(int)

gap_75 = sct_data['time_since_last'].quantile(0.75)
sct_data['is_long_gap'] = (sct_data['time_since_last'] > gap_75).astype(int)

# --- 2g. LAG FEATURES ---
print("   [2g] Lag features...")

for feat in ['Now_BW', 'machine_speed_drv39', 'rush_drag_current']:
    if feat in sct_data.columns:
        sct_data[f'{feat}_lag1'] = sct_data[feat].shift(1)
        sct_data[f'{feat}_diff'] = sct_data[feat].diff()

sct_data['prev_SCT_2'] = sct_data[sct_target].shift(2)
sct_data['sct_momentum'] = sct_data['prev_SCT'] - sct_data['prev_SCT_2']

# Drop rows without prev_SCT
sct_data = sct_data.dropna(subset=['prev_SCT'])
print(f"   Final samples: {len(sct_data):,}")

# =============================================================================
# STEP 3: PREPARE FEATURES
# =============================================================================
print("\n3. Preparing features...")

exclude_cols = [sct_target, 'DATETIME', 'timestamp', 'prev_SCT_2']
all_features = [col for col in sct_data.columns
                if col not in exclude_cols
                and sct_data[col].dtype in ['float64', 'int64', 'float32', 'int32']
                and not col.startswith('QCS')]

print(f"   Total features: {len(all_features)}")

# =============================================================================
# STEP 4: TRAIN/TEST SPLIT
# =============================================================================
print("\n4. Train/test split...")

split_idx = int(len(sct_data) * 0.8)
train_data = sct_data.iloc[:split_idx].copy()
test_data = sct_data.iloc[split_idx:].copy()

print(f"   Train: {len(train_data):,}, Test: {len(test_data):,}")

X_train = train_data[all_features].copy()
y_train = train_data[sct_target].copy()
X_test = test_data[all_features].copy()
y_test = test_data[sct_target].copy()

# Handle missing/inf values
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
# STEP 5: FEATURE SELECTION
# =============================================================================
print("\n5. Feature selection...")

rf_quick = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
rf_quick.fit(X_train_sc, y_train)

importances = pd.DataFrame({
    'feature': all_features,
    'importance': rf_quick.feature_importances_
}).sort_values('importance', ascending=False)

top_features = importances[importances['importance'] > 0.001]['feature'].tolist()
print(f"   Selected: {len(top_features)} features")

X_train_sel = X_train[top_features]
X_test_sel = X_test[top_features]

scaler_final = StandardScaler()
X_train_f = scaler_final.fit_transform(X_train_sel)
X_test_f = scaler_final.transform(X_test_sel)

print("   Top 10 features:")
for _, row in importances.head(10).iterrows():
    print(f"      {row['feature']}: {row['importance']:.4f}")

# =============================================================================
# STEP 6: TRAIN MODELS
# =============================================================================
print("\n6. Training models...")

results = []

# Baseline
print("   [a] Baseline...")
baseline_pred = test_data['prev_SCT'].values
baseline_r2 = r2_score(y_test, baseline_pred)
baseline_rmse = np.sqrt(mean_squared_error(y_test, baseline_pred))
results.append({'Model': 'Baseline (prev_SCT)', 'R2': baseline_r2, 'RMSE': baseline_rmse})
print(f"       R2: {baseline_r2:.4f}")

# Random Forest
print("   [b] Random Forest...")
rf = RandomForestRegressor(n_estimators=300, max_depth=15, min_samples_split=5,
                           min_samples_leaf=2, random_state=42, n_jobs=-1)
rf.fit(X_train_f, y_train)
rf_pred = rf.predict(X_test_f)
rf_r2 = r2_score(y_test, rf_pred)
rf_rmse = np.sqrt(mean_squared_error(y_test, rf_pred))
results.append({'Model': 'Random Forest', 'R2': rf_r2, 'RMSE': rf_rmse})
print(f"       R2: {rf_r2:.4f}")

# Gradient Boosting
print("   [c] Gradient Boosting...")
gb = GradientBoostingRegressor(n_estimators=300, max_depth=6, learning_rate=0.05,
                                subsample=0.8, random_state=42)
gb.fit(X_train_f, y_train)
gb_pred = gb.predict(X_test_f)
gb_r2 = r2_score(y_test, gb_pred)
gb_rmse = np.sqrt(mean_squared_error(y_test, gb_pred))
results.append({'Model': 'Gradient Boosting', 'R2': gb_r2, 'RMSE': gb_rmse})
print(f"       R2: {gb_r2:.4f}")

# XGBoost
if XGB_AVAILABLE:
    print("   [d] XGBoost...")
    xgb_model = xgb.XGBRegressor(n_estimators=500, max_depth=6, learning_rate=0.05,
                                  subsample=0.8, colsample_bytree=0.8, reg_alpha=0.1,
                                  reg_lambda=1.0, random_state=42, n_jobs=-1)
    xgb_model.fit(X_train_f, y_train, eval_set=[(X_test_f, y_test)], verbose=False)
    xgb_pred = xgb_model.predict(X_test_f)
    xgb_r2 = r2_score(y_test, xgb_pred)
    xgb_rmse = np.sqrt(mean_squared_error(y_test, xgb_pred))
    results.append({'Model': 'XGBoost', 'R2': xgb_r2, 'RMSE': xgb_rmse})
    print(f"       R2: {xgb_r2:.4f}")

# LightGBM
if LGB_AVAILABLE:
    print("   [e] LightGBM...")
    lgb_model = lgb.LGBMRegressor(n_estimators=500, max_depth=6, learning_rate=0.05,
                                   subsample=0.8, colsample_bytree=0.8, reg_alpha=0.1,
                                   reg_lambda=1.0, random_state=42, n_jobs=-1, verbose=-1)
    lgb_model.fit(X_train_f, y_train)
    lgb_pred = lgb_model.predict(X_test_f)
    lgb_r2 = r2_score(y_test, lgb_pred)
    lgb_rmse = np.sqrt(mean_squared_error(y_test, lgb_pred))
    results.append({'Model': 'LightGBM', 'R2': lgb_r2, 'RMSE': lgb_rmse})
    print(f"       R2: {lgb_r2:.4f}")

# Ensemble
print("   [f] Ensemble...")
models_for_ensemble = [('RF', rf_pred, rf_r2), ('GB', gb_pred, gb_r2)]
if XGB_AVAILABLE:
    models_for_ensemble.append(('XGB', xgb_pred, xgb_r2))
if LGB_AVAILABLE:
    models_for_ensemble.append(('LGB', lgb_pred, lgb_r2))

total_r2 = sum([m[2] for m in models_for_ensemble])
ensemble_pred = np.zeros_like(rf_pred)
for name, pred, r2 in models_for_ensemble:
    ensemble_pred += (r2 / total_r2) * pred

ensemble_r2 = r2_score(y_test, ensemble_pred)
ensemble_rmse = np.sqrt(mean_squared_error(y_test, ensemble_pred))
results.append({'Model': 'Ensemble', 'R2': ensemble_r2, 'RMSE': ensemble_rmse})
print(f"       R2: {ensemble_r2:.4f}")

# =============================================================================
# STEP 7: RESULTS
# =============================================================================
print("\n" + "=" * 80)
print("RESULTS SUMMARY")
print("=" * 80)

results_df = pd.DataFrame(results).sort_values('R2', ascending=False)
print(results_df.to_string(index=False))

best = results_df.iloc[0]
print(f"\nBEST MODEL: {best['Model']}")
print(f"R2:   {best['R2']:.4f}")
print(f"RMSE: {best['RMSE']:.4f}")
print(f"Improvement over baseline: {((best['R2'] - baseline_r2) / baseline_r2 * 100):.1f}%")

# =============================================================================
# STEP 8: SAVE MODEL
# =============================================================================
print("\n" + "=" * 80)
print("SAVING MODEL")
print("=" * 80)

if XGB_AVAILABLE and results_df.iloc[0]['Model'] == 'XGBoost':
    best_model = xgb_model
    best_pred = xgb_pred
elif LGB_AVAILABLE and results_df.iloc[0]['Model'] == 'LightGBM':
    best_model = lgb_model
    best_pred = lgb_pred
elif results_df.iloc[0]['Model'] == 'Gradient Boosting':
    best_model = gb
    best_pred = gb_pred
else:
    best_model = rf
    best_pred = rf_pred

joblib.dump(best_model, '/home/madhusoodhantg/Documents/Czero/sct_model_v2.joblib')
joblib.dump(scaler_final, '/home/madhusoodhantg/Documents/Czero/sct_scaler_v2.joblib')

with open('/home/madhusoodhantg/Documents/Czero/sct_features_v2.txt', 'w') as f:
    f.write(f"# Model: {best['Model']}\n")
    f.write(f"# R2: {best['R2']:.4f}\n")
    f.write(f"# RMSE: {best['RMSE']:.4f}\n\n")
    for feat in top_features:
        f.write(f"{feat}\n")

results_df.to_csv('/home/madhusoodhantg/Documents/Czero/sct_model_v2_results.csv', index=False)

print("Saved: sct_model_v2.joblib")
print("Saved: sct_scaler_v2.joblib")
print("Saved: sct_features_v2.txt")
print("Saved: sct_model_v2_results.csv")

# =============================================================================
# STEP 9: VISUALIZATION
# =============================================================================
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

ax1 = axes[0, 0]
ax1.scatter(y_test, best_pred, alpha=0.3, s=10)
ax1.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2)
ax1.set_xlabel('Actual SCT')
ax1.set_ylabel('Predicted SCT')
ax1.set_title(f"Actual vs Predicted (R2={best['R2']:.4f})")
ax1.grid(True, alpha=0.3)

ax2 = axes[0, 1]
errors = best_pred - y_test.values
ax2.hist(errors, bins=50, edgecolor='black', alpha=0.7)
ax2.axvline(0, color='r', linestyle='--')
ax2.set_xlabel('Error')
ax2.set_title(f'Error Distribution (Mean={errors.mean():.3f})')

ax3 = axes[1, 0]
colors = ['green' if r > 0.7 else 'orange' if r > 0.5 else 'red' for r in results_df['R2']]
ax3.barh(results_df['Model'], results_df['R2'], color=colors)
ax3.axvline(0.84, color='blue', linestyle='--', label='Target')
ax3.set_xlabel('R2')
ax3.set_title('Model Comparison')
ax3.legend()

ax4 = axes[1, 1]
n = min(200, len(y_test))
ax4.plot(range(n), y_test.iloc[-n:].values, label='Actual', alpha=0.7)
ax4.plot(range(n), best_pred[-n:], label='Predicted', alpha=0.7)
ax4.set_xlabel('Sample')
ax4.set_ylabel('SCT')
ax4.set_title('Time Series (Last 200)')
ax4.legend()

plt.tight_layout()
plt.savefig('/home/madhusoodhantg/Documents/Czero/sct_model_v2_plot.png', dpi=150)
plt.show()
print("\nSaved: sct_model_v2_plot.png")

# =============================================================================
# FINAL SUMMARY
# =============================================================================
print("\n" + "=" * 80)
print("FINAL SUMMARY")
print("=" * 80)
print(f"Previous Best:  R2 = 0.6524")
print(f"Current Best:   R2 = {best['R2']:.4f}")
print(f"Target:         R2 = 0.84")
print(f"Gap to Target:  {(0.84 - best['R2']) * 100:.2f} points")
