"""
SCT Prediction vs Actual Comparison Script
Loads the trained model and compares predictions with actual QCS SCT values
"""

import pandas as pd
import numpy as np
import joblib
from datetime import datetime

print("="*80)
print("SCT PREDICTION VS ACTUAL COMPARISON")
print("="*80)

# Load data
print("\n1. Loading data...")
df = pd.read_csv('/home/madhusoodhantg/Documents/Czero/merged_variables.csv')
print(f"   Total rows: {len(df):,}")

# Parse timestamp
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Load model and scaler
print("\n2. Loading model and scaler...")
model = joblib.load('/home/madhusoodhantg/Documents/Czero/sct_prediction_model.joblib')
scaler = joblib.load('/home/madhusoodhantg/Documents/Czero/sct_feature_scaler.joblib')
print(f"   Model type: {type(model).__name__}")

# Read feature list
with open('/home/madhusoodhantg/Documents/Czero/sct_model_features.txt', 'r') as f:
    lines = f.readlines()
    features = [line.strip() for line in lines if line.strip() and not line.startswith('#')]
print(f"   Features needed: {len(features)}")

# Filter to rows with actual SCT values (for comparison)
print("\n3. Filtering to rows with actual SCT measurements...")
df_sct = df[df['QCS_SCT'].notna() & (df['QCS_SCT'] > 0)].copy()
print(f"   Rows with SCT measurements: {len(df_sct):,}")

# Remove rows with Now_BW = 0 or NaN (non-production)
df_sct = df_sct[(df_sct['Now_BW'].notna()) & (df_sct['Now_BW'] > 0)].copy()
print(f"   After removing non-production: {len(df_sct):,}")

# Sort by timestamp
df_sct = df_sct.sort_values('timestamp').reset_index(drop=True)

# Create required features
print("\n4. Engineering features...")

# prev_SCT - previous SCT value
df_sct['prev_SCT'] = df_sct['QCS_SCT'].shift(1)

# time_since_last - minutes since last measurement
df_sct['time_since_last'] = df_sct['timestamp'].diff().dt.total_seconds() / 60

# Polynomial features
df_sct['Now_BW_squared'] = df_sct['Now_BW'] ** 2
df_sct['rush_drag_squared'] = df_sct['rush_drag_current'] ** 2

# Interaction features
df_sct['BW_x_headbox_pressure'] = df_sct['Now_BW'] * df_sct['headbox_stilling_chamber_pressure']
df_sct['BW_x_speed'] = df_sct['Now_BW'] * df_sct['machine_speed_drv39']
df_sct['BW_x_rush_drag'] = df_sct['Now_BW'] * df_sct['rush_drag_current']

# Rolling features (approximate - using SCT measurement intervals)
# Since we're looking at SCT measurement points only, rolling stats are tricky
# We'll use a window-based approach on the measurement sequence
df_sct['Now_BW_rolling_120'] = df_sct['Now_BW'].rolling(window=3, min_periods=1).mean()  # ~120 min if ~40 min between measurements
df_sct['speed_rolling_15'] = df_sct['machine_speed_drv39'].rolling(window=2, min_periods=1).mean()
df_sct['rush_drag_rolling_15'] = df_sct['rush_drag_current'].rolling(window=2, min_periods=1).mean()

# Hidden gem features (check if they exist in data)
if 'tappi_drying_rate' not in df_sct.columns:
    df_sct['tappi_drying_rate'] = 0  # placeholder
if 'steam_per_ton' not in df_sct.columns:
    df_sct['steam_per_ton'] = 0  # placeholder

# Threshold features
bw_median = df_sct['Now_BW'].median()
speed_median = df_sct['machine_speed_drv39'].median()
df_sct['is_heavy_bw'] = (df_sct['Now_BW'] > bw_median).astype(int)
df_sct['is_slow_speed'] = (df_sct['machine_speed_drv39'] < speed_median).astype(int)

# Time gap features
df_sct['log_time_gap'] = np.log1p(df_sct['time_since_last'].fillna(0))
time_gap_75th = df_sct['time_since_last'].quantile(0.75)
df_sct['is_long_gap'] = (df_sct['time_since_last'] > time_gap_75th).astype(int)

# Drop first row (no prev_SCT)
df_sct = df_sct.iloc[1:].copy()

# Check for missing features
print("\n5. Checking feature availability...")
missing_features = [f for f in features if f not in df_sct.columns]
if missing_features:
    print(f"   WARNING: Missing features: {missing_features}")
    # Create placeholders for missing features
    for f in missing_features:
        df_sct[f] = 0

available_features = [f for f in features if f in df_sct.columns]
print(f"   Available features: {len(available_features)}/{len(features)}")

# Prepare feature matrix
X = df_sct[features].copy()

# Handle any remaining NaN values
X = X.fillna(X.median())

# Scale features
print("\n6. Scaling features and making predictions...")
X_scaled = scaler.transform(X)

# Make predictions
predictions = model.predict(X_scaled)

# Add predictions to dataframe
df_sct['Predicted_SCT'] = predictions
df_sct['Actual_SCT'] = df_sct['QCS_SCT']
df_sct['Error'] = df_sct['Predicted_SCT'] - df_sct['Actual_SCT']
df_sct['Abs_Error'] = np.abs(df_sct['Error'])

# Calculate metrics
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

r2 = r2_score(df_sct['Actual_SCT'], df_sct['Predicted_SCT'])
rmse = np.sqrt(mean_squared_error(df_sct['Actual_SCT'], df_sct['Predicted_SCT']))
mae = mean_absolute_error(df_sct['Actual_SCT'], df_sct['Predicted_SCT'])

print("\n" + "="*80)
print("PREDICTION METRICS")
print("="*80)
print(f"R² Score:  {r2:.4f}")
print(f"RMSE:      {rmse:.4f} lbs")
print(f"MAE:       {mae:.4f} lbs")

# Side-by-side comparison table
print("\n" + "="*80)
print("SIDE-BY-SIDE COMPARISON (Sample of 50 rows)")
print("="*80)

# Select evenly spaced samples
sample_indices = np.linspace(0, len(df_sct)-1, 50, dtype=int)
comparison_df = df_sct.iloc[sample_indices][['timestamp', 'Actual_SCT', 'Predicted_SCT', 'Error', 'prev_SCT', 'Now_BW', 'machine_speed_drv39']].copy()
comparison_df.columns = ['Timestamp', 'Actual', 'Predicted', 'Error', 'Prev_SCT', 'BW', 'Speed']

# Format for display
pd.set_option('display.max_rows', 60)
pd.set_option('display.width', 200)
pd.set_option('display.float_format', '{:.2f}'.format)

print(comparison_df.to_string(index=False))

# Save full comparison to CSV
output_file = '/home/madhusoodhantg/Documents/Czero/sct_prediction_comparison.csv'
comparison_full = df_sct[['timestamp', 'Actual_SCT', 'Predicted_SCT', 'Error', 'Abs_Error', 'prev_SCT', 'Now_BW', 'machine_speed_drv39']].copy()
comparison_full.to_csv(output_file, index=False)
print(f"\n\nFull comparison saved to: {output_file}")
print(f"Total predictions: {len(comparison_full):,}")

# Summary statistics by SCT range
print("\n" + "="*80)
print("ERROR ANALYSIS BY SCT RANGE")
print("="*80)

df_sct['SCT_range'] = pd.cut(df_sct['Actual_SCT'], bins=[0, 8, 9, 10, 11, 15], labels=['<8', '8-9', '9-10', '10-11', '>11'])
range_stats = df_sct.groupby('SCT_range').agg({
    'Actual_SCT': 'count',
    'Abs_Error': ['mean', 'std']
}).round(3)
range_stats.columns = ['Count', 'Mean_Error', 'Std_Error']
print(range_stats)

# Best and worst predictions
print("\n" + "="*80)
print("BEST PREDICTIONS (Lowest Error)")
print("="*80)
best = df_sct.nsmallest(10, 'Abs_Error')[['timestamp', 'Actual_SCT', 'Predicted_SCT', 'Error']]
print(best.to_string(index=False))

print("\n" + "="*80)
print("WORST PREDICTIONS (Highest Error)")
print("="*80)
worst = df_sct.nlargest(10, 'Abs_Error')[['timestamp', 'Actual_SCT', 'Predicted_SCT', 'Error']]
print(worst.to_string(index=False))

print("\n" + "="*80)
print("DONE!")
print("="*80)
