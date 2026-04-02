A Market Matures: Key Factors Shaping ERCOT's Battery Revenue Landscape
=========================================================================

An interactive Streamlit dashboard exploring how battery storage and load
growth are reshaping electricity price dynamics in ERCOT — and what that means for
battery energy storage (BESS) investment decisions.


Data Sources
------------
All data covers 2022-2025 and uses ERCOT Day-Ahead Market (DAM) prices.

1. Day-Ahead Settlement Point Prices (DAM SPP)
   - Source: ERCOT via gridstatus Python library
   - Scope: Hourly prices for 4 load zones (LZ_WEST, LZ_HOUSTON, LZ_NORTH, LZ_SOUTH)
   - Files: data/price_clean.csv (zone-level), data/price_ercot_avg.csv (ERCOT-wide avg)

2. ERCOT Fuel Mix / Power Storage
   - Source: GridStatus.io API (free tier)
   - Scope: 5-minute data resampled to hourly; includes power_storage, solar, wind,
     natural_gas, coal_and_lignite, nuclear, hydro, other
   - File: data/storage_hourly.csv

3. Energy Storage Resources (ESR)
   - Source: ERCOT via gridstatus Python library
   - Scope: Single-day snapshot of battery fleet net output (MW), includes charging
     (negative values) and discharging (positive values)
   - File: data/esr_snapshot.csv

Note: All prices are Day-Ahead, not Real-Time. Real-Time prices exhibit higher
volatility and larger spreads. TB2 values from this dashboard will be lower than
Real-Time benchmarks (e.g. Modo Energy reports RT-based TB2).


Repository Structure
--------------------
app_final_v2.py           Streamlit dashboard application
data_pipeline.py          Data fetch and cleaning script (converted from notebook)
requirements.txt          Python dependencies
data/                     CSV data files (not tracked in git — see data_pipeline.py)
  price_clean.csv         Hourly DAM prices by load zone, 2022-2025
  price_ercot_avg.csv     Hourly ERCOT-wide average DAM price, 2022-2025
  storage_hourly.csv      Hourly fuel mix data including battery storage, 2023-2025
  esr_snapshot.csv        Single-day ESR battery fleet snapshot


Setup
-----
1. Clone the repo
2. Install dependencies:  pip install -r requirements.txt
3. Run the data pipeline:  python data_pipeline.py
   (requires gridstatus and gridstatusio packages; GridStatus.io API key for fuel mix)
4. Launch the dashboard:   streamlit run app_final_v2.py


References
----------
- McKinsey: How US battery operators can navigate a transitioning energy market
  https://www.mckinsey.com/industries/energy-and-materials/our-insights/blog/how-us-battery-operators-can-navigate-a-transitioning-energy-market
- EIA: Solar capacity additions are changing the shape of daily electricity supply in Texas
  https://www.eia.gov/todayinenergy/detail.php?id=61783
- Modo Energy: TB Price Spreads Explainer
  https://modoenergy.com/research/en/top-bottom-tb-price-spreads-revenue-benchmark-us-iso-explainer
- Modo Energy: Ten key drivers of lower BESS revenues in 2024
  https://modoenergy.com/research/ercot-battery-energy-storage-systems-revenues-top-ten-key-drivers-buildout-capacity-ancillary-services-day-ahead-real-time-solar-generation-power-prices-2024
- Amperon: The Rise of the Duck Curve in ERCOT
  https://www.amperon.co/blog/the-rise-of-the-duck-curve-in-ercot-a-shift-in-net-demand-peak-and-the-future-of-solar-power-integration


Built by Hannah Kamen | April 2026
