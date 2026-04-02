"""
Data pipeline for ERCOT Battery Revenue Dashboard

Retrieves hourly day-ahead electricity prices (DAM) and battery charge/discharge
data for 2022-2025 from ERCOT using the gridstatus library and GridStatus.io API.

Usage:
    python data_pipeline.py

Requirements:
    pip install gridstatus gridstatusio pandas

"""

import gridstatus
from gridstatusio import GridStatusClient
import pandas as pd
from datetime import date, timedelta

BASEPATH = "data/"

# ──────────────────────────────────────────────
# 1. Day-Ahead Settlement Point Prices (2022-2025)
# ──────────────────────────────────────────────
print("Fetching day-ahead settlement point prices (2022-2025)...")
iso = gridstatus.Ercot()

# Get hourly day-ahead settlement prices for 2022-2025
df_price0 = pd.concat([iso.get_dam_spp(year=y) for y in range(2022, 2026)])

# Limit to load zone data (ERCOT pricing regions)
df_price = df_price0[df_price0["Location Type"] == "Load Zone"]

# Save raw pull
df_price.to_csv(BASEPATH + "ercot_dam_prices_2022_2025.csv", index=False)
print(f"  Raw prices saved: {len(df_price)} rows")

# ──────────────────────────────────────────────
# 2. ERCOT Fuel Mix via GridStatus.io API
# ──────────────────────────────────────────────
# NOTE: This pull requires a GridStatus.io API key and is subject to free-tier
# row limits. The initial pull is commented out to avoid exceeding the monthly
# quota on re-runs. Uncomment to re-pull.
#
# client = GridStatusClient("YOUR_API_KEY_HERE")
# df = client.get_dataset(
#     "ercot_fuel_mix",
#     start="2023-01-01",
#     end="2026-01-01",
#     limit=1000000
# )
# df.to_csv(BASEPATH + "ercot_fuel_mix_2023_2025.csv", index=False)

# Load previously saved fuel mix data
print("Loading fuel mix data from saved CSV...")
df_storage = pd.read_csv(BASEPATH + "ercot_fuel_mix_2023_2025.csv")

# ──────────────────────────────────────────────
# 3. Prep price data for Streamlit app
# ──────────────────────────────────────────────
print("Preparing price data...")
zones_main = ["LZ_WEST", "LZ_HOUSTON", "LZ_NORTH", "LZ_SOUTH"]
df_price_clean = df_price[df_price["Location"].isin(zones_main)].copy()
df_price_clean["Interval Start"] = pd.to_datetime(
    df_price_clean["Interval Start"]
).dt.tz_convert("US/Central")
df_price_clean["hour"] = df_price_clean["Interval Start"].dt.hour
df_price_clean["year"] = df_price_clean["Interval Start"].dt.year
df_price_clean["month"] = df_price_clean["Interval Start"].dt.month

# Calculate ERCOT-wide average price across all load zones per timestamp
df_ercot_avg = (
    df_price[df_price["Location Type"] == "Load Zone"]
    .groupby("Interval Start")["SPP"]
    .mean()
    .reset_index()
    .rename(columns={"SPP": "price_avg"})
)
df_ercot_avg["Interval Start"] = pd.to_datetime(
    df_ercot_avg["Interval Start"]
).dt.tz_convert("US/Central")
df_ercot_avg["hour"] = df_ercot_avg["Interval Start"].dt.hour
df_ercot_avg["year"] = df_ercot_avg["Interval Start"].dt.year

print(f"  Zone prices: {len(df_price_clean)} rows, zones: {df_price_clean['Location'].unique()}")
print(f"  ERCOT avg: {len(df_ercot_avg)} rows")

# ──────────────────────────────────────────────
# 4. Prep storage/fuel mix data — resample 5-min to hourly
# ──────────────────────────────────────────────
print("Preparing storage data (resampling to hourly)...")
df_storage["interval_start_utc"] = pd.to_datetime(df_storage["interval_start_utc"], utc=True)
df_storage["interval_start_ct"] = df_storage["interval_start_utc"].dt.tz_convert("US/Central")

fuel_cols = [
    "power_storage", "solar", "coal_and_lignite",
    "hydro", "nuclear", "wind", "natural_gas", "other"
]
df_storage_hourly = (
    df_storage
    .set_index("interval_start_ct")[fuel_cols]
    .resample("1h")
    .mean()
    .reset_index()
)
df_storage_hourly["hour"] = df_storage_hourly["interval_start_ct"].dt.hour
df_storage_hourly["year"] = df_storage_hourly["interval_start_ct"].dt.year
df_storage_hourly["month"] = df_storage_hourly["interval_start_ct"].dt.month

print(f"  Storage hourly: {len(df_storage_hourly)} rows")
print(f"  Power storage range: {df_storage_hourly['power_storage'].min():.0f} to {df_storage_hourly['power_storage'].max():.0f} MW")
print(f"  Solar range: {df_storage_hourly['solar'].min():.0f} to {df_storage_hourly['solar'].max():.0f} MW")

# ──────────────────────────────────────────────
# 5. Save processed data
# ──────────────────────────────────────────────
print("Saving processed data...")
df_price_clean.to_csv(BASEPATH + "price_clean.csv", index=False)
df_ercot_avg.to_csv(BASEPATH + "price_ercot_avg.csv", index=False)
df_storage_hourly.to_csv(BASEPATH + "storage_hourly.csv", index=False)

# ──────────────────────────────────────────────
# 6. ESR snapshot — single-day battery fleet data
# ──────────────────────────────────────────────
print("Fetching ESR snapshot (yesterday's battery fleet data)...")
yesterday = date.today() - timedelta(days=1)
df_esr = iso.get_energy_storage_resources(yesterday.strftime("%Y-%m-%d"))
df_esr.to_csv(BASEPATH + "esr_snapshot.csv", index=False)

# Verify charge/discharge pattern
df_esr["hour"] = pd.to_datetime(df_esr["Time"]).dt.hour
print("  ESR hourly average net output (MW):")
print(df_esr.groupby("hour")["Net Output"].mean().to_string())

print("\nDone. All data saved to data/ directory.")
