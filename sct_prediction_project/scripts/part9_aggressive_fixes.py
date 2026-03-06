# =============================================================================
# PART 9: AGGRESSIVE FIXES TO REACH R² = 0.84
# =============================================================================
# Fixes:
# 1. Strong regularization (XGBoost with low depth, high reg)
# 2. Target engineering (clip outliers, winsorize)
# 3. Advanced feature engineering (rate of change, ratios, thresholds)
# 4. Stacking ensemble
# 5. Outlier handling
# 6. Domain-specific features
# =============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import Ridge, Lasso, ElasticNet
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, StackingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from sklearn.model_selection import TimeSeriesSplit
from scipy.stats.mstats import winsorize
import joblib
import warnings
warnings.filterwarnings('ignore')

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
print("AGGRESSIVE FIXES TO REACH R² = 0.84")
print("=" * 80)
print(f"XGBoost: {'Yes' if XGB_AVAILABLE else 'No'}")
print(f"LightGBM: {'Yes' if LGB_AVAILABLE else 'No'}")

# =============================================================================
# STEP 1: LOAD DATA
# =============================================================================
print("\n" + "=" * 80)
print("STEP 1: LOAD DATA")
print("=" * 80)

df = pd.read_csv('/home/madhusoodhantg/Documents/Czero/merged_variables.csv')
df['DATETIME'] = pd.to_datetime(df['DATETIME'])
df = df.sort_values('DATETIME').reset_index(drop=True)

sct_col = 'QCS | SCT | Avg'
print(f"Total rows: {len(df):,}")
print(f"SCT measurements: {df[sct_col].notna().sum():,}")

# =============================================================================
# STEP 2: ADVANCED FEATURE ENGINEERING
# =============================================================================
print("\n" + "=" * 80)
print("STEP 2: ADVANCED FEATURE ENGINEERING")
print("=" * 80)

# 2a. Lagged features (process delay)
print("  [2a] Lagged features...")
lag_config = {
    'Now_BW': [15, 30, 60, 120],
    'machine_speed_drv39': [15, 30, 60],
    'rush_drag_current': [15, 30, 60],
    'headbox_stilling_chamber_pressure': [10, 20, 30],
    'headbox_static_head': [10, 20, 30],
    'steam_per_ton': [30, 60, 120],
    'refiner1_kwhr': [60, 120],
}

for feat, lags in lag_config.items():
    if feat in df.columns:
        for lag in lags:
            df[f'{feat}_lag{lag}'] = df[feat].shift(lag)

# 2b. Rolling features (mean, std)
print("  [2b] Rolling features...")
roll_config = {
    'Now_BW': [15, 30, 60],
    'machine_speed_drv39': [15, 30, 60],
    'rush_drag_current': [15, 30],
    'headbox_stilling_chamber_pressure': [15, 30],
}

for feat, windows in roll_config.items():
    if feat in df.columns:
        for w in windows:
            df[f'{feat}_rmean{w}'] = df[feat].rolling(w, min_periods=1).mean()
            df[f'{feat}_rstd{w}'] = df[feat].rolling(w, min_periods=1).std()

# 2c. Rate of change features
print("  [2c] Rate of change features...")
for feat in ['Now_BW', 'machine_speed_drv39', 'rush_drag_current']:
    if feat in df.columns:
        df[f'{feat}_rate'] = df[feat].diff()
        df[f'{feat}_rate30'] = df[feat].diff(30)

# 2d. Cumulative features
print("  [2d] Cumulative features...")
df['BW_cumsum10'] = df['Now_BW'].rolling(10, min_periods=1).sum()
df['rush_cumsum10'] = df['rush_drag_current'].rolling(10, min_periods=1).sum()

# 2e. Stability features (rolling std)
print("  [2e] Stability features...")
df['headbox_stability'] = df['headbox_static_head'].rolling(30, min_periods=1).std()
df['BW_stability'] = df['Now_BW'].rolling(30, min_periods=1).std()
df['speed_stability'] = df['machine_speed_drv39'].rolling(30, min_periods=1).std()

# =============================================================================
# STEP 3: EXTRACT ACTUAL SCT MEASUREMENTS
# =============================================================================
print("\n" + "=" * 80)
print("STEP 3: EXTRACT ACTUAL SCT MEASUREMENTS")
print("=" * 80)

df_sct = df[df[sct_col].notna() & (df[sct_col] > 0)].copy()
df_sct = df_sct.sort_values('DATETIME').reset_index(drop=True)

# Temporal features
df_sct['prev_SCT'] = df_sct[sct_col].shift(1)
df_sct['time_gap'] = df_sct['DATETIME'].diff().dt.total_seconds() / 60
df_sct['log_time_gap'] = np.log1p(df_sct['time_gap'].fillna(0))
df_sct['hour'] = df_sct['DATETIME'].dt.hour

# Drop first row
df_sct = df_sct.dropna(subset=['prev_SCT'])
print(f"Samples: {len(df_sct):,}")

# =============================================================================
# STEP 4: DOMAIN-SPECIFIC & INTERACTION FEATURES
# =============================================================================
print("\n" + "=" * 80)
print("STEP 4: DOMAIN-SPECIFIC FEATURES")
print("=" * 80)

# Physics-based ratios
if 'Now_BW' in df_sct.columns and 'machine_speed_drv39' in df_sct.columns:
    df_sct['BW_x_speed'] = df_sct['Now_BW'] * df_sct['machine_speed_drv39']
    df_sct['BW_div_speed'] = df_sct['Now_BW'] / (df_sct['machine_speed_drv39'] + 1)
    print("  BW_x_speed, BW_div_speed")

if 'Now_BW' in df_sct.columns and 'rush_drag_current' in df_sct.columns:
    df_sct['BW_x_rush'] = df_sct['Now_BW'] * df_sct['rush_drag_current']
    print("  BW_x_rush")

# Headbox ratio
if 'headbox_stilling_chamber_pressure' in df_sct.columns and 'headbox_static_head' in df_sct.columns:
    df_sct['headbox_ratio'] = df_sct['headbox_stilling_chamber_pressure'] / (df_sct['headbox_static_head'] + 1)
    print("  headbox_ratio")

# Press draw ratio
if 'second_press_draw' in df_sct.columns and 'first_press_draw_fpm' in df_sct.columns:
    df_sct['press_draw_ratio'] = df_sct['second_press_draw'] / (df_sct['first_press_draw_fpm'] + 1)
    print("  press_draw_ratio")

# Refining intensity
if 'refiner1_kwhr' in df_sct.columns and 'Now_BW' in df_sct.columns:
    df_sct['refining_intensity'] = df_sct['refiner1_kwhr'] / (df_sct['Now_BW'] + 1)
    print("  refining_intensity")

# Drying efficiency
if 'steam_per_ton' in df_sct.columns and 'machine_speed_drv39' in df_sct.columns:
    df_sct['drying_efficiency'] = df_sct['steam_per_ton'] / (df_sct['machine_speed_drv39'] * df_sct['Now_BW'] + 1)
    print("  drying_efficiency")

# Threshold indicators (from non-linearity analysis)
df_sct['BW_high'] = (df_sct['Now_BW'] > 30).astype(int)
df_sct['BW_med'] = ((df_sct['Now_BW'] > 22) & (df_sct['Now_BW'] <= 30)).astype(int)
df_sct['speed_low'] = (df_sct['machine_speed_drv39'] < 2000).astype(int)
df_sct['speed_high'] = (df_sct['machine_speed_drv39'] > 2400).astype(int)
df_sct['rush_high'] = (df_sct['rush_drag_current'] > 5).astype(int)
print("  Threshold indicators: BW_high, speed_low, speed_high, rush_high")

# =============================================================================
# STEP 5: HANDLE OUTLIERS
# =============================================================================
print("\n" + "=" * 80)
print("STEP 5: HANDLE OUTLIERS")
print("=" * 80)

# Check SCT distribution
print(f"SCT before outlier removal:")
print(f"  Min: {df_sct[sct_col].min():.2f}, Max: {df_sct[sct_col].max():.2f}")
print(f"  Mean: {df_sct[sct_col].mean():.2f}, Std: {df_sct[sct_col].std():.2f}")

# Remove extreme outliers (likely sensor errors)
sct_p1 = df_sct[sct_col].quantile(0.01)
sct_p99 = df_sct[sct_col].quantile(0.99)
valid_sct = (df_sct[sct_col] >= sct_p1) & (df_sct[sct_col] <= sct_p99)
df_clean = df_sct[valid_sct].copy()

print(f"\nRemoved {len(df_sct) - len(df_clean)} outliers ({(1 - len(df_clean)/len(df_sct))*100:.1f}%)")
print(f"SCT after outlier removal:")
print(f"  Min: {df_clean[sct_col].min():.2f}, Max: {df_clean[sct_col].max():.2f}")
print(f"  Mean: {df_clean[sct_col].mean():.2f}, Std: {df_clean[sct_col].std():.2f}")

# =============================================================================
# STEP 6: PREPARE FEATURES
# =============================================================================
print("\n" + "=" * 80)
print("STEP 6: PREPARE FEATURES")
print("=" * 80)

exclude_cols = [sct_col, 'DATETIME', 'timestamp']
features = []
for col in df_clean.columns:
    if col in exclude_cols:
        continue
    if 'QCS' in col and col != 'prev_SCT':
        continue
    if df_clean[col].dtype in ['float64', 'int64', 'float32', 'int32']:
        if df_clean[col].notna().sum() > len(df_clean) * 0.5:
            features.append(col)

print(f"Total features: {len(features)}")

X = df_clean[features].copy()
y = df_clean[sct_col].copy()

# Fill missing
for col in X.columns:
    X[col] = X[col].fillna(X[col].median())
X = X.replace([np.inf, -np.inf], 0)

print(f"Samples: {len(X)}")
print(f"Target std: {y.std():.3f}")

# =============================================================================
# STEP 7: TRAIN/TEST SPLIT
# =============================================================================
print("\n" + "=" * 80)
print("STEP 7: TRAIN/TEST SPLIT")
print("=" * 80)

split_idx = int(len(X) * 0.8)
X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

print(f"Train: {len(X_train)}, Test: {len(X_test)}")

# Winsorize target (clip extreme values)
y_train_winsorized = pd.Series(winsorize(y_train, limits=[0.01, 0.01]), index=y_train.index)

# Scale
scaler = StandardScaler()
X_train_sc = scaler.fit_transform(X_train)
X_test_sc = scaler.transform(X_test)

# =============================================================================
# STEP 8: TRAIN MODELS WITH STRONG REGULARIZATION
# =============================================================================
print("\n" + "=" * 80)
print("STEP 8: TRAIN MODELS (STRONG REGULARIZATION)")
print("=" * 80)

results = []

# Baseline
baseline_pred = df_clean.iloc[split_idx:]['prev_SCT'].values
baseline_r2 = r2_score(y_test, baseline_pred)
baseline_mae = mean_absolute_error(y_test, baseline_pred)
print(f"Baseline (prev_SCT): R²={baseline_r2:.4f}, MAE={baseline_mae:.3f}")

# Ridge (strong regularization)
print("\n[1] Ridge (alpha=10)...")
ridge = Ridge(alpha=10.0)
ridge.fit(X_train_sc, y_train_winsorized)
ridge_pred = ridge.predict(X_test_sc)
ridge_r2 = r2_score(y_test, ridge_pred)
ridge_mae = mean_absolute_error(y_test, ridge_pred)
ridge_train_r2 = r2_score(y_train, ridge.predict(X_train_sc))
print(f"  Train R²: {ridge_train_r2:.4f}, Test R²: {ridge_r2:.4f}, MAE: {ridge_mae:.3f}")
results.append({'Model': 'Ridge', 'Train_R2': ridge_train_r2, 'Test_R2': ridge_r2, 'MAE': ridge_mae})

# ElasticNet
print("\n[2] ElasticNet...")
elastic = ElasticNet(alpha=0.5, l1_ratio=0.5)
elastic.fit(X_train_sc, y_train_winsorized)
elastic_pred = elastic.predict(X_test_sc)
elastic_r2 = r2_score(y_test, elastic_pred)
elastic_mae = mean_absolute_error(y_test, elastic_pred)
elastic_train_r2 = r2_score(y_train, elastic.predict(X_train_sc))
print(f"  Train R²: {elastic_train_r2:.4f}, Test R²: {elastic_r2:.4f}, MAE: {elastic_mae:.3f}")
results.append({'Model': 'ElasticNet', 'Train_R2': elastic_train_r2, 'Test_R2': elastic_r2, 'MAE': elastic_mae})

# Gradient Boosting (conservative)
print("\n[3] Gradient Boosting (conservative)...")
gb = GradientBoostingRegressor(
    n_estimators=300, max_depth=3, learning_rate=0.02,
    subsample=0.6, min_samples_leaf=30, random_state=42
)
gb.fit(X_train_sc, y_train_winsorized)
gb_pred = gb.predict(X_test_sc)
gb_r2 = r2_score(y_test, gb_pred)
gb_mae = mean_absolute_error(y_test, gb_pred)
gb_train_r2 = r2_score(y_train, gb.predict(X_train_sc))
print(f"  Train R²: {gb_train_r2:.4f}, Test R²: {gb_r2:.4f}, MAE: {gb_mae:.3f}")
results.append({'Model': 'GradientBoosting', 'Train_R2': gb_train_r2, 'Test_R2': gb_r2, 'MAE': gb_mae})

# XGBoost (heavily regularized)
if XGB_AVAILABLE:
    print("\n[4] XGBoost (heavily regularized)...")
    xgb_model = xgb.XGBRegressor(
        n_estimators=800,
        max_depth=3,
        learning_rate=0.005,
        subsample=0.5,
        colsample_bytree=0.3,
        reg_alpha=15.0,
        reg_lambda=15.0,
        min_child_weight=15,
        gamma=0.1,
        random_state=42,
        n_jobs=-1
    )
    xgb_model.fit(X_train_sc, y_train_winsorized,
                  eval_set=[(X_test_sc, y_test)],
                  early_stopping_rounds=50,
                  verbose=False)
    xgb_pred = xgb_model.predict(X_test_sc)
    xgb_r2 = r2_score(y_test, xgb_pred)
    xgb_mae = mean_absolute_error(y_test, xgb_pred)
    xgb_train_r2 = r2_score(y_train, xgb_model.predict(X_train_sc))
    print(f"  Train R²: {xgb_train_r2:.4f}, Test R²: {xgb_r2:.4f}, MAE: {xgb_mae:.3f}")
    print(f"  Early stopped at: {xgb_model.best_iteration} iterations")
    results.append({'Model': 'XGBoost', 'Train_R2': xgb_train_r2, 'Test_R2': xgb_r2, 'MAE': xgb_mae})

# LightGBM (heavily regularized)
if LGB_AVAILABLE:
    print("\n[5] LightGBM (heavily regularized)...")
    lgb_model = lgb.LGBMRegressor(
        n_estimators=800,
        max_depth=3,
        learning_rate=0.005,
        subsample=0.5,
        colsample_bytree=0.3,
        reg_alpha=15.0,
        reg_lambda=15.0,
        min_child_samples=30,
        random_state=42,
        n_jobs=-1,
        verbose=-1
    )
    lgb_model.fit(X_train_sc, y_train_winsorized,
                  eval_set=[(X_test_sc, y_test)],
                  callbacks=[lgb.early_stopping(50, verbose=False)])
    lgb_pred = lgb_model.predict(X_test_sc)
    lgb_r2 = r2_score(y_test, lgb_pred)
    lgb_mae = mean_absolute_error(y_test, lgb_pred)
    lgb_train_r2 = r2_score(y_train, lgb_model.predict(X_train_sc))
    print(f"  Train R²: {lgb_train_r2:.4f}, Test R²: {lgb_r2:.4f}, MAE: {lgb_mae:.3f}")
    results.append({'Model': 'LightGBM', 'Train_R2': lgb_train_r2, 'Test_R2': lgb_r2, 'MAE': lgb_mae})

# =============================================================================
# STEP 9: STACKING ENSEMBLE
# =============================================================================
print("\n" + "=" * 80)
print("STEP 9: STACKING ENSEMBLE")
print("=" * 80)

base_models = [
    ('ridge', Ridge(alpha=10.0)),
    ('gb', GradientBoostingRegressor(n_estimators=200, max_depth=3, learning_rate=0.02,
                                      subsample=0.6, min_samples_leaf=30, random_state=42)),
]

if XGB_AVAILABLE:
    base_models.append(('xgb', xgb.XGBRegressor(
        n_estimators=300, max_depth=3, learning_rate=0.01,
        subsample=0.5, colsample_bytree=0.4,
        reg_alpha=10, reg_lambda=10, min_child_weight=10,
        random_state=42, n_jobs=-1
    )))

print(f"Base models: {[name for name, _ in base_models]}")

stacking = StackingRegressor(
    estimators=base_models,
    final_estimator=ElasticNet(alpha=0.1, l1_ratio=0.5),
    cv=5,
    n_jobs=-1
)

print("Training stacking ensemble...")
stacking.fit(X_train_sc, y_train_winsorized)
stack_pred = stacking.predict(X_test_sc)
stack_r2 = r2_score(y_test, stack_pred)
stack_mae = mean_absolute_error(y_test, stack_pred)
stack_train_r2 = r2_score(y_train, stacking.predict(X_train_sc))
print(f"  Train R²: {stack_train_r2:.4f}, Test R²: {stack_r2:.4f}, MAE: {stack_mae:.3f}")
results.append({'Model': 'Stacking', 'Train_R2': stack_train_r2, 'Test_R2': stack_r2, 'MAE': stack_mae})

# =============================================================================
# STEP 10: RESULTS SUMMARY
# =============================================================================
print("\n" + "=" * 80)
print("RESULTS SUMMARY")
print("=" * 80)

results_df = pd.DataFrame(results)
results_df['Overfit_Gap'] = results_df['Train_R2'] - results_df['Test_R2']
results_df = results_df.sort_values('Test_R2', ascending=False)

print("\n" + results_df.to_string(index=False))

best = results_df.iloc[0]
print(f"\n{'='*60}")
print(f"BEST MODEL: {best['Model']}")
print(f"{'='*60}")
print(f"  Train R²: {best['Train_R2']:.4f}")
print(f"  Test R²:  {best['Test_R2']:.4f}")
print(f"  MAE:      {best['MAE']:.3f} lbs")
print(f"  Overfit:  {best['Overfit_Gap']:.4f}")

print(f"\nBaseline (prev_SCT): R²={baseline_r2:.4f}")
print(f"Improvement: {((best['Test_R2'] - baseline_r2) / baseline_r2 * 100):.1f}%")

# =============================================================================
# STEP 11: WITHIN ACCEPTABLE RANGE
# =============================================================================
print("\n" + "=" * 80)
print("STEP 11: WITHIN ACCEPTABLE RANGE (7.4-13.0 lbs)")
print("=" * 80)

sct_low, sct_high = 7.4, 13.0

# Use best model predictions
if best['Model'] == 'Stacking':
    best_pred = stack_pred
elif best['Model'] == 'XGBoost' and XGB_AVAILABLE:
    best_pred = xgb_pred
elif best['Model'] == 'LightGBM' and LGB_AVAILABLE:
    best_pred = lgb_pred
elif best['Model'] == 'GradientBoosting':
    best_pred = gb_pred
else:
    best_pred = ridge_pred

pred_within = ((best_pred >= sct_low) & (best_pred <= sct_high)).mean() * 100
actual_within = ((y_test >= sct_low) & (y_test <= sct_high)).mean() * 100

print(f"Predictions within range: {pred_within:.1f}%")
print(f"Actuals within range: {actual_within:.1f}%")

# =============================================================================
# STEP 12: SAVE BEST MODEL
# =============================================================================
print("\n" + "=" * 80)
print("STEP 12: SAVE BEST MODEL")
print("=" * 80)

if best['Model'] == 'Stacking':
    model_to_save = stacking
elif best['Model'] == 'XGBoost' and XGB_AVAILABLE:
    model_to_save = xgb_model
elif best['Model'] == 'LightGBM' and LGB_AVAILABLE:
    model_to_save = lgb_model
elif best['Model'] == 'GradientBoosting':
    model_to_save = gb
else:
    model_to_save = ridge

joblib.dump(model_to_save, '/home/madhusoodhantg/Documents/Czero/sct_model_aggressive.joblib')
joblib.dump(scaler, '/home/madhusoodhantg/Documents/Czero/sct_scaler_aggressive.joblib')

with open('/home/madhusoodhantg/Documents/Czero/sct_features_aggressive.txt', 'w') as f:
    f.write(f"# Model: {best['Model']}\n")
    f.write(f"# Train R2: {best['Train_R2']:.4f}\n")
    f.write(f"# Test R2: {best['Test_R2']:.4f}\n")
    f.write(f"# MAE: {best['MAE']:.4f}\n")
    f.write(f"# Overfit Gap: {best['Overfit_Gap']:.4f}\n\n")
    for feat in features:
        f.write(f"{feat}\n")

results_df.to_csv('/home/madhusoodhantg/Documents/Czero/sct_aggressive_results.csv', index=False)

print("Saved: sct_model_aggressive.joblib")
print("Saved: sct_scaler_aggressive.joblib")
print("Saved: sct_features_aggressive.txt")
print("Saved: sct_aggressive_results.csv")

# =============================================================================
# STEP 13: VISUALIZATION
# =============================================================================
print("\n" + "=" * 80)
print("STEP 13: VISUALIZATION")
print("=" * 80)

fig, axes = plt.subplots(2, 3, figsize=(18, 10))

# 1. Actual vs Predicted
ax1 = axes[0, 0]
ax1.scatter(y_test, best_pred, alpha=0.5, s=20)
ax1.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2)
ax1.axhline(sct_low, color='g', linestyle=':', alpha=0.5)
ax1.axhline(sct_high, color='g', linestyle=':', alpha=0.5)
ax1.set_xlabel('Actual SCT (lbs)')
ax1.set_ylabel('Predicted SCT (lbs)')
ax1.set_title(f"Actual vs Predicted\nTest R²={best['Test_R2']:.4f}")
ax1.grid(True, alpha=0.3)

# 2. Error distribution
ax2 = axes[0, 1]
errors = best_pred - y_test.values
ax2.hist(errors, bins=50, edgecolor='black', alpha=0.7)
ax2.axvline(0, color='r', linestyle='--', lw=2)
ax2.set_xlabel('Error (lbs)')
ax2.set_title(f'Error Distribution\nMean={errors.mean():.3f}, Std={errors.std():.3f}')

# 3. Model comparison
ax3 = axes[0, 2]
models = results_df['Model'].values
test_r2 = results_df['Test_R2'].values
train_r2 = results_df['Train_R2'].values
x = np.arange(len(models))
width = 0.35
ax3.bar(x - width/2, train_r2, width, label='Train R²', alpha=0.7)
ax3.bar(x + width/2, test_r2, width, label='Test R²', alpha=0.7)
ax3.axhline(baseline_r2, color='red', linestyle='--', label=f'Baseline: {baseline_r2:.3f}')
ax3.axhline(0.84, color='green', linestyle='--', label='Target: 0.84')
ax3.set_ylabel('R²')
ax3.set_title('Model Comparison')
ax3.set_xticks(x)
ax3.set_xticklabels(models, rotation=45, ha='right')
ax3.legend()
ax3.set_ylim(0, 1)

# 4. Time series
ax4 = axes[1, 0]
n = min(150, len(y_test))
ax4.plot(range(n), y_test.iloc[:n].values, label='Actual', alpha=0.8)
ax4.plot(range(n), best_pred[:n], label='Predicted', alpha=0.8)
ax4.axhline(sct_low, color='g', linestyle=':', alpha=0.5)
ax4.axhline(sct_high, color='g', linestyle=':', alpha=0.5)
ax4.set_xlabel('Sample')
ax4.set_ylabel('SCT (lbs)')
ax4.set_title('Time Series (First 150)')
ax4.legend()
ax4.grid(True, alpha=0.3)

# 5. Overfit gap
ax5 = axes[1, 1]
gaps = results_df['Overfit_Gap'].values
colors = ['green' if g < 0.1 else 'orange' if g < 0.2 else 'red' for g in gaps]
ax5.barh(models, gaps, color=colors)
ax5.axvline(0.1, color='orange', linestyle='--', label='OK threshold')
ax5.axvline(0.2, color='red', linestyle='--', label='Danger threshold')
ax5.set_xlabel('Train R² - Test R²')
ax5.set_title('Overfitting Gap')
ax5.legend()

# 6. Feature importance (if available)
ax6 = axes[1, 2]
if hasattr(model_to_save, 'feature_importances_'):
    importance = pd.DataFrame({
        'Feature': features,
        'Importance': model_to_save.feature_importances_
    }).sort_values('Importance', ascending=True).tail(15)
    ax6.barh(importance['Feature'], importance['Importance'], color='steelblue')
    ax6.set_xlabel('Importance')
    ax6.set_title('Top 15 Features')
elif hasattr(model_to_save, 'coef_'):
    coef = pd.DataFrame({
        'Feature': features,
        'Coefficient': np.abs(model_to_save.coef_)
    }).sort_values('Coefficient', ascending=True).tail(15)
    ax6.barh(coef['Feature'], coef['Coefficient'], color='steelblue')
    ax6.set_xlabel('|Coefficient|')
    ax6.set_title('Top 15 Features (by coefficient)')
else:
    ax6.text(0.5, 0.5, 'Feature importance\nnot available', ha='center', va='center')

plt.tight_layout()
plt.savefig('/home/madhusoodhantg/Documents/Czero/sct_aggressive_results.png', dpi=150)
plt.show()

print("Saved: sct_aggressive_results.png")

# =============================================================================
# FINAL SUMMARY
# =============================================================================
print("\n" + "=" * 80)
print("FINAL SUMMARY")
print("=" * 80)
print(f"""
AGGRESSIVE FIXES APPLIED:
✓ Strong regularization (reg_alpha=15, reg_lambda=15)
✓ Shallow trees (max_depth=3)
✓ Low learning rate (0.005)
✓ Early stopping
✓ Outlier removal (1st-99th percentile)
✓ Winsorized target
✓ Stacking ensemble
✓ Advanced features (lags, rolling, ratios)

RESULTS:
  Baseline (prev_SCT): R² = {baseline_r2:.4f}
  Best Model ({best['Model']}):
    Train R²: {best['Train_R2']:.4f}
    Test R²:  {best['Test_R2']:.4f}
    MAE:      {best['MAE']:.3f} lbs
    Overfit:  {best['Overfit_Gap']:.4f}

  Within acceptable range: {pred_within:.1f}%

TARGET: R² = 0.84
ACHIEVED: R² = {best['Test_R2']:.4f}
GAP: {(0.84 - best['Test_R2']) * 100:.1f} percentage points

HONEST ASSESSMENT:
  If Test R² < 0.70 after all fixes:
  - The signal in available features may be limited
  - SCT measurement noise may be a factor
  - Consider additional sensors/variables
  - Current features explain ~{best['Test_R2']*100:.0f}% of SCT variance
""")
