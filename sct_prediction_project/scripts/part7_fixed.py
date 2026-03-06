# =============================================================================
# SCT PREDICTION: AVERAGE INPUT VALUES OVER 2.5 HOUR WINDOW
# =============================================================================

import pandas as pd
import numpy as np
import joblib
from sklearn.metrics import r2_score, mean_squared_error
import matplotlib.pyplot as plt

print("=" * 80)
print("SCT PREDICTION USING 2.5 HOUR AVERAGED INPUTS")
print("=" * 80)

# =============================================================================
# STEP 1: LOAD DATA AND MODEL
# =============================================================================
print("\n1. Loading data and model...")

# Load raw data
df = pd.read_csv('/home/madhusoodhantg/Documents/Czero/merged_variables.csv')
df['DATETIME'] = pd.to_datetime(df['DATETIME'])
df = df.sort_values('DATETIME').reset_index(drop=True)

print(f"   Total rows: {len(df):,}")
print(f"   Date range: {df['DATETIME'].min()} to {df['DATETIME'].max()}")

# Load V3 model
model = joblib.load('/home/madhusoodhantg/Documents/Czero/sct_model_v3.joblib')
scaler = joblib.load('/home/madhusoodhantg/Documents/Czero/sct_scaler_v3.joblib')

# Load feature list
with open('/home/madhusoodhantg/Documents/Czero/sct_features_v3.txt', 'r') as f:
    lines = f.readlines()
    features = [line.strip() for line in lines if line.strip() and not line.startswith('#')]

print(f"   Model features: {len(features)}")

# =============================================================================
# STEP 2: FIND SCT MEASUREMENT TIMES
# =============================================================================
print("\n2. Finding SCT measurement times...")

# SCT column name
sct_col = 'QCS | SCT | Avg'

# Get rows with SCT measurements
sct_times = df[df[sct_col].notna() & (df[sct_col] > 0)][['DATETIME', sct_col]].copy()
sct_times = sct_times.sort_values('DATETIME').reset_index(drop=True)

print(f"   Total SCT measurements: {len(sct_times):,}")

# Calculate time gaps between measurements
sct_times['time_since_prev'] = sct_times['DATETIME'].diff().dt.total_seconds() / 60
sct_times['prev_SCT'] = sct_times[sct_col].shift(1)

print(f"   Average gap: {sct_times['time_since_prev'].mean():.1f} minutes")

# =============================================================================
# STEP 3: CALCULATE 2.5 HOUR AVERAGES
# =============================================================================
print("\n3. Calculating 2.5 hour (150 min) averages before each SCT...")

window_minutes = 150  # 2.5 hours

# Raw features to average
raw_features = [
    'Now_BW', 'machine_speed_drv39', 'rush_drag_current',
    'headbox_stilling_chamber_pressure', 'headbox_static_head',
    'headbox_flow', 'headbox_diff_pressure', 'headbox_dilution_pipe_pressure',
    'pm_dilution_screen_pressure', 'dilution_header_flow_ratio',
    'step_foil_box3_pressure', 'wet_suction_box1_pressure',
    'steam_per_ton', 'tappi_drying_rate', 'heat_recovery_temp',
    '3rd_dryer_section_pressure', 'refiner1_kwhr', 'refiner2_kwhr',
    'second_press_draw', 'second_section_draw', 'after_dryer_draw_pct',
    'first_press_draw_fpm', 'first_press_draw_pct',
    '2nd_press_nip_dewatering', '2nd_top_felt_uhle_flow',
    'pickup_felt_uhle_flow', 'uhle_box_total_flow', 'uhle_box_tank3_level',
    'deculator_pressure', 'suction_pickup_roll_pressure',
    'refiner_outlet_freeness', 'refiner_recirc_pct', 'sec_for_refiners',
    'refiner1_inlet_pressure', 'refiner1_outlet_pressure',
    'refiner1_outlet_flow', 'refiner2_outlet_flow',
    'stock_storage_tower_level', 'rejects_collection_tank_level',
    'primary_coarse_screen_accepts', 'secondary_coarse_screen_accepts',
    'tertiary_fine_screen_dilution', 'tertiary_fine_screen_rejects',
    'quaternary_cleaners_rejects', 'primary_reverse_cleaners_flow',
    'pm_excess_ww_chest_level', 'spill_containment_tank_level',
    'vacuum_sump_pit_level'
]

raw_features = [f for f in raw_features if f in df.columns]
print(f"   Available raw features: {len(raw_features)}")

results = []

for idx in range(1, len(sct_times)):
    sct_time = sct_times.iloc[idx]['DATETIME']
    actual_sct = sct_times.iloc[idx][sct_col]
    prev_sct = sct_times.iloc[idx]['prev_SCT']

    # Window: 2.5 hours before SCT
    window_start = sct_time - pd.Timedelta(minutes=window_minutes)
    window_end = sct_time

    # Get data in window
    window_data = df[(df['DATETIME'] >= window_start) & (df['DATETIME'] < window_end)]

    if len(window_data) < 10:
        continue

    # Calculate averages
    avg_values = {}
    for feat in raw_features:
        if feat in window_data.columns:
            avg_values[feat] = window_data[feat].mean()

    # Temporal features
    avg_values['prev_SCT'] = prev_sct
    avg_values['time_gap'] = sct_times.iloc[idx]['time_since_prev']
    avg_values['log_time_gap'] = np.log1p(avg_values['time_gap']) if avg_values['time_gap'] else 0
    avg_values['hour'] = sct_time.hour
    avg_values['segment_id'] = 0

    # Engineered features
    if 'Now_BW' in avg_values:
        avg_values['Now_BW_sq'] = avg_values['Now_BW'] ** 2
    if 'rush_drag_current' in avg_values:
        avg_values['rush_drag_current_sq'] = avg_values['rush_drag_current'] ** 2
    if 'machine_speed_drv39' in avg_values:
        avg_values['machine_speed_drv39_sq'] = avg_values['machine_speed_drv39'] ** 2

    if 'Now_BW' in avg_values and 'machine_speed_drv39' in avg_values:
        avg_values['BW_x_speed'] = avg_values['Now_BW'] * avg_values['machine_speed_drv39']
    if 'Now_BW' in avg_values and 'rush_drag_current' in avg_values:
        avg_values['BW_x_rush'] = avg_values['Now_BW'] * avg_values['rush_drag_current']
    if 'Now_BW' in avg_values and 'headbox_stilling_chamber_pressure' in avg_values:
        avg_values['BW_x_hbp'] = avg_values['Now_BW'] * avg_values['headbox_stilling_chamber_pressure']

    # Threshold features
    avg_values['is_heavy_bw'] = 1 if avg_values.get('Now_BW', 0) > 23 else 0
    avg_values['is_slow_spd'] = 1 if avg_values.get('machine_speed_drv39', 9999) < 2200 else 0
    avg_values['is_long_gap'] = 1 if avg_values.get('time_gap', 0) > 150 else 0

    results.append({
        'timestamp': sct_time,
        'actual_SCT': actual_sct,
        'prev_SCT': prev_sct,
        'window_rows': len(window_data),
        **avg_values
    })

results_df = pd.DataFrame(results)
print(f"   Processed {len(results_df):,} SCT measurements")

# =============================================================================
# STEP 4: PREDICT
# =============================================================================
print("\n4. Making predictions...")

# Fill missing features
for feat in features:
    if feat not in results_df.columns:
        results_df[feat] = 0

X = results_df[features].copy()
for col in X.columns:
    X[col] = X[col].fillna(X[col].median())
X = X.replace([np.inf, -np.inf], 0)

X_scaled = scaler.transform(X)
predictions = model.predict(X_scaled)

results_df['predicted_SCT'] = predictions
results_df['error'] = results_df['predicted_SCT'] - results_df['actual_SCT']
results_df['abs_error'] = np.abs(results_df['error'])

# =============================================================================
# STEP 5: RESULTS
# =============================================================================
print("\n" + "=" * 80)
print("RESULTS")
print("=" * 80)

r2 = r2_score(results_df['actual_SCT'], results_df['predicted_SCT'])
rmse = np.sqrt(mean_squared_error(results_df['actual_SCT'], results_df['predicted_SCT']))
mae = results_df['abs_error'].mean()

print(f"\nMetrics:")
print(f"  R²:   {r2:.4f}")
print(f"  RMSE: {rmse:.4f} lbs")
print(f"  MAE:  {mae:.4f} lbs")

baseline_r2 = r2_score(results_df['actual_SCT'], results_df['prev_SCT'])
print(f"\nBaseline (prev_SCT): R² = {baseline_r2:.4f}")
print(f"Improvement: {((r2 - baseline_r2) / baseline_r2 * 100):.1f}%")

# =============================================================================
# STEP 6: SIDE-BY-SIDE COMPARISON
# =============================================================================
print("\n" + "=" * 80)
print("SIDE-BY-SIDE COMPARISON (30 samples)")
print("=" * 80)

sample_idx = np.linspace(0, len(results_df)-1, 30, dtype=int)
comparison = results_df.iloc[sample_idx][['timestamp', 'actual_SCT', 'predicted_SCT', 'error', 'prev_SCT', 'Now_BW', 'machine_speed_drv39']].copy()
comparison.columns = ['Timestamp', 'Actual', 'Predicted', 'Error', 'Prev_SCT', 'Avg_BW', 'Avg_Speed']

print(comparison.round(2).to_string(index=False))

# =============================================================================
# STEP 7: SAVE
# =============================================================================
output_file = '/home/madhusoodhantg/Documents/Czero/sct_window_prediction_results.csv'
results_df[['timestamp', 'actual_SCT', 'predicted_SCT', 'error', 'abs_error',
            'prev_SCT', 'Now_BW', 'machine_speed_drv39', 'time_gap']].to_csv(output_file, index=False)
print(f"\nSaved: {output_file}")

# =============================================================================
# STEP 8: PLOT
# =============================================================================
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

ax1 = axes[0, 0]
ax1.scatter(results_df['actual_SCT'], results_df['predicted_SCT'], alpha=0.4, s=15)
ax1.plot([results_df['actual_SCT'].min(), results_df['actual_SCT'].max()],
         [results_df['actual_SCT'].min(), results_df['actual_SCT'].max()], 'r--', lw=2)
ax1.set_xlabel('Actual SCT (lbs)')
ax1.set_ylabel('Predicted SCT (lbs)')
ax1.set_title(f'Actual vs Predicted (2.5hr avg)\nR² = {r2:.4f}')
ax1.grid(True, alpha=0.3)

ax2 = axes[0, 1]
ax2.hist(results_df['error'], bins=50, edgecolor='black', alpha=0.7)
ax2.axvline(0, color='r', linestyle='--', lw=2)
ax2.set_xlabel('Error (lbs)')
ax2.set_title(f'Error Distribution\nMean={results_df["error"].mean():.2f}, Std={results_df["error"].std():.2f}')

ax3 = axes[1, 0]
n = min(100, len(results_df))
ax3.plot(range(n), results_df['actual_SCT'].iloc[:n], label='Actual', alpha=0.8)
ax3.plot(range(n), results_df['predicted_SCT'].iloc[:n], label='Predicted', alpha=0.8)
ax3.set_xlabel('Sample')
ax3.set_ylabel('SCT (lbs)')
ax3.set_title('Time Series (First 100)')
ax3.legend()
ax3.grid(True, alpha=0.3)

ax4 = axes[1, 1]
ax4.scatter(results_df['actual_SCT'], results_df['abs_error'], alpha=0.4, s=15)
ax4.set_xlabel('Actual SCT (lbs)')
ax4.set_ylabel('Absolute Error (lbs)')
ax4.set_title('Error vs Actual SCT')
ax4.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/madhusoodhantg/Documents/Czero/sct_window_prediction_plot.png', dpi=150)
plt.show()

print("\nSaved: sct_window_prediction_plot.png")
print("\nDONE!")
