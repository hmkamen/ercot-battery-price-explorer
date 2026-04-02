import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# page config

st.set_page_config(
    page_title="A Market Matures: Key Factors Shaping ERCOT's Battery Revenue Landscape",
    layout="wide",
)


st.markdown("""
<style>
    .stMarkdown p, .stMarkdown li {
        font-size: 1.35rem;
    }
</style>
""", unsafe_allow_html=True)

# load data

@st.cache_data
def load_data():
    price = pd.read_csv("data/price_clean.csv")
    price["Interval Start"] = pd.to_datetime(price["Interval Start"], utc=True).dt.tz_convert("US/Central")
    # Ensure derived columns exist
    if "year" not in price.columns:
        price["year"] = price["Interval Start"].dt.year
    if "hour" not in price.columns:
        price["hour"] = price["Interval Start"].dt.hour
    if "month" not in price.columns:
        price["month"] = price["Interval Start"].dt.month

    price_avg = pd.read_csv("data/price_ercot_avg.csv")
    price_avg["Interval Start"] = pd.to_datetime(price_avg["Interval Start"], utc=True).dt.tz_convert("US/Central")
    if "year" not in price_avg.columns:
        price_avg["year"] = price_avg["Interval Start"].dt.year
    if "hour" not in price_avg.columns:
        price_avg["hour"] = price_avg["Interval Start"].dt.hour

    storage = pd.read_csv("data/storage_hourly.csv")
    storage["interval_start_ct"] = pd.to_datetime(storage["interval_start_ct"], utc=True).dt.tz_convert("US/Central")
    if "year" not in storage.columns:
        storage["year"] = storage["interval_start_ct"].dt.year
    if "hour" not in storage.columns:
        storage["hour"] = storage["interval_start_ct"].dt.hour

    return price, price_avg, storage

df_price, df_price_avg, df_storage = load_data()

YEAR_COLORS = {
    2022: "#bdd7e7",
    2023: "#6baed6",
    2024: "#3182bd",
    2025: "#08519c",
}

def compute_tb2(prices):
    """TB2 spread: mean of top 2 hourly prices minus mean of bottom 2 hourly prices."""
    sorted_p = prices.sort_values()
    bottom2 = sorted_p.iloc[:2].mean()
    top2 = sorted_p.iloc[-2:].mean()
    return top2 - bottom2

# ──────────────────────────────────────────────
# Pre-compute TB2 spread by year (used in both Panel 1 metrics and Panel 2)
# ──────────────────────────────────────────────
df_tb2 = df_price_avg.copy()
df_tb2["date"] = df_tb2["Interval Start"].dt.date
daily_tb2 = df_tb2.groupby(["year", "date"])["price_avg"].apply(compute_tb2).reset_index()
daily_tb2.columns = ["year", "date", "tb2"]
yearly_tb2 = daily_tb2.groupby("year")["tb2"].mean().reset_index()
tb2_vals = yearly_tb2.set_index("year")["tb2"].to_dict()


# header

st.title("A Market Matures: Key Factors Shaping ERCOT's Battery Revenue Landscape")
st.markdown("""
Between 2022 and 2025, ERCOT added over 12 GW of battery storage capacity, in close tandem
with a solar buildout that tripled installed capacity to ~33 GW. As BESS revenue shifts from
steady ancillary service contracts toward volatile energy arbitrage, the key factors that determine
project economics are changing. **Price spread compression**, driven by battery
saturation, and **demand-driven scarcity events** can pull revenues in opposite directions,
and these tradeoffs can vary sharply by location.

This tool explores the mechanics behind these two key revenue forces, and shows why siting and market timing are
becoming critical investment decisions as ERCOT's storage market matures.
""")

months = list(range(1, 13))  # All year


# panel 1 solar buildout creates volatility needed for price arbitrage with battery resources

st.markdown("---")
st.header("1. Renewable Buildout Creates Opportunity for Battery Arbitrage")
st.markdown("""
Between 2022 and 2025, ERCOT's solar capacity tripled from ~12 GW to ~33 GW.
Solar only generates during daylight hours, so it floods the grid at midday and disappears
at sunset, creating the characteristic **"duck curve"**: a deep midday price trough
and a sharp evening ramp as gas plants scramble to fill the gap.
The volatility introduced by solar invites battery revenue generation by means of intraday arbitrage:
battery sites charge during the midday "trough" and sell that electricity back to the grid during peak demand hours. The chart below shows how a deepening trough and increased peak coincided with solar buildout,
creating conditions favorable for battery revenue generation by means of arbitrage. Notably, ERCOT's solar capacity increases also shifted peak pricing to later in the evening.
""")

zone_selection = st.selectbox(
    "Select zone",
    ["ERCOT Average", "LZ_WEST", "LZ_HOUSTON", "LZ_NORTH", "LZ_SOUTH"],
    key="panel1_zone",
)

# calc hourly profiles compare  2022 vs 2025
compare_years_p1 = [2022, 2025]
if zone_selection == "ERCOT Average":
    df_p1 = df_price_avg[
        (df_price_avg["year"].isin(compare_years_p1)) &
        (df_price_avg["Interval Start"].dt.month.isin(months))
    ]
    profile = df_p1.groupby(["year", "hour"])["price_avg"].mean().reset_index()
    price_col = "price_avg"
else:
    df_p1 = df_price[
        (df_price["Location"] == zone_selection) &
        (df_price["year"].isin(compare_years_p1)) &
        (df_price["Interval Start"].dt.month.isin(months))
    ]
    profile = df_p1.groupby(["year", "hour"])["SPP"].mean().reset_index()
    price_col = "SPP"

# normalize to mean to isolate effect of shape of curve
yearly_means = profile.groupby("year")[price_col].mean().rename("year_mean")
profile = profile.merge(yearly_means, on="year")
profile["normalized"] = (profile[price_col] / profile["year_mean"]) * 100

fig1 = go.Figure()

# 2022 series
yr22 = profile[profile["year"] == 2022]
fig1.add_trace(go.Scatter(
    x=yr22["hour"], y=yr22["normalized"],
    mode="lines+markers",
    name="2022 (~12 GW solar, ~2 GW battery)",
    line=dict(color="#bdd7e7", width=3, dash="dash"),
    marker=dict(size=5),
))

# 2025 series
yr25 = profile[profile["year"] == 2025]
fig1.add_trace(go.Scatter(
    x=yr25["hour"], y=yr25["normalized"],
    mode="lines+markers",
    name="2025 (~33 GW solar, ~14 GW battery)",
    line=dict(color="#08519c", width=3),
    marker=dict(size=5),
))

# reference line at 100%
fig1.add_hline(y=100, line_dash="dot", line_color="gray", opacity=0.4,
               annotation_text="Daily mean", annotation_position="bottom right")

# annotations
if len(yr22) > 0 and len(yr25) > 0:
    # mark 2022 peak
    peak_h_22 = yr22.loc[yr22["normalized"].idxmax(), "hour"]
    peak_v_22 = yr22["normalized"].max()
    fig1.add_annotation(
        x=peak_h_22, y=peak_v_22,
        text=f"2022 peak: {int(peak_h_22)}:00",
        showarrow=True, arrowhead=2, ax=-50, ay=-30,
        font=dict(size=11, color="#6baed6"),
    )
    # mark 2025 peak
    peak_h_25 = yr25.loc[yr25["normalized"].idxmax(), "hour"]
    peak_v_25 = yr25["normalized"].max()
    fig1.add_annotation(
        x=peak_h_25, y=peak_v_25,
        text=f"2025 peak: {int(peak_h_25)}:00",
        showarrow=True, arrowhead=2, ax=50, ay=-30,
        font=dict(size=11, color="#08519c"),
    )
    # mark  midday trough
    trough_h_25 = yr25.loc[yr25["normalized"].idxmin(), "hour"]
    trough_v_25 = yr25["normalized"].min()
    fig1.add_annotation(
        x=trough_h_25, y=trough_v_25,
        text="Midday solar\ntrough",
        showarrow=True, arrowhead=2, ax=0, ay=40,
        font=dict(size=11, color="#d73027"),
    )

fig1.update_layout(
    xaxis_title="Hour of Day (Central Time)",
    yaxis_title="% of Daily Mean Price",
    xaxis=dict(dtick=2, range=[-0.5, 23.5]),
    hovermode="x unified",
    height=480,
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
)

st.plotly_chart(fig1, use_container_width=True)

# # metrics — use TB2 spread for consistency with rest of dashboard
# if len(yr22) > 0 and len(yr25) > 0:
#     peak_hour_22 = yr22.loc[yr22[price_col].idxmax(), "hour"]
#     peak_hour_25 = yr25.loc[yr25[price_col].idxmax(), "hour"]

#     tb2_22 = tb2_vals.get(2022, 0)
#     tb2_25 = tb2_vals.get(2025, 0)

#     col1, col2, col3 = st.columns(3)
#     col1.metric("Peak Hour Shift", f"{int(peak_hour_22)}:00 → {int(peak_hour_25)}:00",
#                 delta=f"{int(peak_hour_25 - peak_hour_22)} hours later")
#     col2.metric("2022 Avg Daily TB2 Spread", f"${tb2_22:.0f}/MWh")
#     col3.metric("2025 Avg Daily TB2 Spread", f"${tb2_25:.0f}/MWh",
#                 delta=f"${tb2_25 - tb2_22:.0f} vs 2022")


# panel 2: Key Levers

st.markdown("---")
st.header("2. Key Levers Impacting BESS Revenue")

st.markdown("""
Battery revenue depends on the daily price spread. Two important forces that impact spread are pulling it
in opposite directions: **load growth** widens it, while **battery saturation** compresses it. The [TB2 spread](https://modoenergy.com/research/en/top-bottom-tb-price-spreads-revenue-benchmark-us-iso-explainer) measures the sum of the two highest hourly prices
minus the sum of the two lowest hourly prices in a given day, matching a 2-hour duration battery cycle. While TB2 spread peaked in 2023, revenue opportunities for battery have decreased markedly since then,
reflecting market saturation as well as decreased load growth due to milder weather conditions.
""")

# TB2 spread by year standalone metrics (tb2_vals already computed above)
tb2_col1, tb2_col2, tb2_col3, tb2_col4 = st.columns(4)
for col, yr in zip([tb2_col1, tb2_col2, tb2_col3, tb2_col4], [2022, 2023, 2024, 2025]):
    val = tb2_vals.get(yr, 0)
    if yr == 2022:
        col.metric(f"{yr} TB2 Spread", f"${val:.0f}/MWh")
    else:
        prev = tb2_vals.get(yr - 1, 0)
        delta = val - prev
        col.metric(f"{yr} TB2 Spread", f"${val:.0f}/MWh",
                   delta=f"${delta:+.0f} vs {yr-1}")

st.subheader("How batteries reshape the price curve — a sample day in ERCOT")
st.markdown("""
The chart below uses ERCOT battery fleet data (Energy Storage Resources report)
sampled from the most recent available day, to show the battery charge/discharge cycle:
batteries consuming power (negative MW) during cheap hours and producing power (positive MW)
during expensive hours.

**This is the mechanism that compresses spreads when battery capacity increases**: substantial battery build-out raises trough prices,
and collective discharging suppresses peak prices, squeezing the TB2 spread from both ends. [McKinsey](https://www.mckinsey.com/industries/energy-and-materials/our-insights/blog/how-us-battery-operators-can-navigate-a-transitioning-energy-market)
estimates that this cannibalization loop is responsible for ~30% of the revenue
decline in ERCOT battery projects in recent years.
""")

# Load ESR snapshot data
@st.cache_data
def load_esr():
    esr = pd.read_csv("data/esr_snapshot.csv")
    esr["Time"] = pd.to_datetime(esr["Time"])
    esr["hour"] = esr["Time"].dt.hour
    return esr

df_esr = load_esr()

#get the first full day because API may return partial data for the next day
all_dates = df_esr["Time"].dt.date.unique()
esr_date = all_dates[0]  # Use first date — this is the requested day
df_esr_day = df_esr[df_esr["Time"].dt.date == esr_date]

# hourly average for that day
esr_hourly = df_esr_day.groupby("hour")["Net Output"].mean().reset_index()

# get price data for the same period,  use 2025 annual average as proxy for shape
price_profile_mech = df_price_avg[
    (df_price_avg["year"] == 2025)
].groupby("hour")["price_avg"].mean().reset_index()

fig2b = make_subplots(specs=[[{"secondary_y": True}]])

# price line w 2025 average shape as context
fig2b.add_trace(
    go.Scatter(
        x=price_profile_mech["hour"],
        y=price_profile_mech["price_avg"],
        mode="lines+markers",
        name="2025 Avg Price ($/MWh)",
        line=dict(color="#08519c", width=2.5),
        marker=dict(size=4),
    ),
    secondary_y=False,
)

# battery net output bars show red for charging, blue for discharging
colors = ["#d73027" if v < 0 else "#4575b4" for v in esr_hourly["Net Output"]]
fig2b.add_trace(
    go.Bar(
        x=esr_hourly["hour"],
        y=esr_hourly["Net Output"],
        name=f"Battery Net Output — {esr_date}",
        marker_color=colors,
        opacity=0.7,
    ),
    secondary_y=True,
)

# zero line for battery axis
fig2b.add_hline(y=0, line_dash="dot", line_color="gray", opacity=0.3,
                secondary_y=True)

# annotations to describe cannibalization logic
# charging annotation (midday trough)
min_hour = esr_hourly.loc[esr_hourly["Net Output"].idxmin(), "hour"]
min_val = esr_hourly["Net Output"].min()
fig2b.add_annotation(
    x=min_hour, y=min_val,
    text="Batteries CHARGE during off-peak hours<br>→ adds demand<br>→ raises trough prices",
    showarrow=True, arrowhead=2, ax=-80, ay=-50,
    font=dict(size=11, color="black"),
    yref="y2",
)

# discharging annotation (evening peak)
max_hour = esr_hourly.loc[esr_hourly["Net Output"].idxmax(), "hour"]
max_val = esr_hourly["Net Output"].max()
fig2b.add_annotation(
    x=max_hour, y=max_val,
    text="Batteries DISCHARGE during peak hours<br>→ adds supply<br>→ suppresses peak prices",
    showarrow=True, arrowhead=2, ax=80, ay=-50,
    font=dict(size=11, color="black"),
    yref="y2",
)

fig2b.update_layout(
    xaxis_title="Hour of Day (Central Time)",
    xaxis=dict(dtick=2, range=[-0.5, 23.5]),
    hovermode="x unified",
    height=500,
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
    barmode="relative",
)
fig2b.update_yaxes(title_text="Avg Price ($/MWh)", secondary_y=False)
fig2b.update_yaxes(title_text="Battery Net Output (MW)", secondary_y=True)

st.plotly_chart(fig2b, use_container_width=True)

# battery fleet stats by year from fuel mix data
batt_col1, batt_col2, batt_col3 = st.columns(3)
for col, yr in zip([batt_col1, batt_col2, batt_col3], [2023, 2024, 2025]):
    yr_data = df_storage[df_storage["year"] == yr]
    if len(yr_data) > 0:
        peak_gw = yr_data["power_storage"].max() / 1000
        prev_yr_data = df_storage[df_storage["year"] == yr - 1]
        if len(prev_yr_data) > 0:
            prev_peak = prev_yr_data["power_storage"].max() / 1000
            col.metric(f"{yr} Peak Battery Output", f"{peak_gw:.1f} GW",
                       delta=f"{peak_gw - prev_peak:+.1f} GW vs {yr-1}")
        else:
            col.metric(f"{yr} Peak Battery Output", f"{peak_gw:.1f} GW")

esr_min = esr_hourly["Net Output"].min()
esr_max = esr_hourly["Net Output"].max()
esr_swing = esr_max - esr_min


# demand / scarcity effect on spreads
st.markdown("---")
st.subheader("How load growth and scarcity shapes the spread")
st.markdown("""
When peak demand approaches supply constraints, marginal pricing spikes —
a small shortfall can increase peak prices drastically, increasing the daily price spread. As an example of short term load growth, the 2023 summer heat wave
created extreme daily spreads that dwarfed those in milder years.

The box plot below shows the **distribution of daily TB2 spreads** each summer (Jun–Sep).
The long upper tail in 2023 represents scarcity events, days when peak demand overwhelmed
available supply and prices spiked.

Going forward, **the locations where demand grows fastest will matter for battery revenue**. Population growth and **data center
expansion**, particularly around Houston and Dallas, are driving structural demand increases
that could sustain wider spreads in those regions even as battery cannibalization may result in spread compression. While demand spikes due to extreme weather represent shorter term fluctuations, the large TB2 associated with scarcity events following load growth from more structural changes will likely matter for future battery revenue.
""")

summer_months = [6, 7, 8, 9]

# compute daily TB2 for each summer
fig_box = go.Figure()
box_colors = {2023: "#d73027", 2024: "#3182bd", 2025: "#08519c"}

for yr in [2023, 2024, 2025]:
    df_summer = df_price_avg[
        (df_price_avg["year"] == yr) &
        (df_price_avg["Interval Start"].dt.month.isin(summer_months))
    ].copy()
    df_summer["date"] = df_summer["Interval Start"].dt.date
    daily_tb2_summer = df_summer.groupby("date")["price_avg"].apply(compute_tb2).reset_index()
    daily_tb2_summer.columns = ["date", "tb2"]

    fig_box.add_trace(go.Box(
        y=daily_tb2_summer["tb2"],
        name=f"Summer {yr}",
        marker_color=box_colors[yr],
        boxmean=True,
    ))

fig_box.update_layout(
    yaxis_title="Daily TB2 Spread ($/MWh)",
    height=450,
    showlegend=False,
)
st.plotly_chart(fig_box, use_container_width=True)



# panel 3: regional Variation — Monthly TB2

st.markdown("---")
st.header("3. Revenue Opportunities Will Depend on How Load Growth and Cannibalization Materialize by Region")

st.markdown("""The chart below shows **monthly average TB2 spread by load zone**. At this granularity,
regional divergence becomes clear — the same month can offer significantly higher spreads in one zone
versus another. For developers and investors, this means that **where a battery is built is becoming more important**: siting decisions that were negligible are now
a primary driver of project economics, due to the spatial variability in key revenue drivers.""")
zone_list = ["LZ_WEST", "LZ_HOUSTON", "LZ_NORTH", "LZ_SOUTH"]
monthly_tb2_records = []
for zone in zone_list:
    for yr in [2022, 2023, 2024, 2025]:
        df_z = df_price[
            (df_price["Location"] == zone) &
            (df_price["year"] == yr)
        ].copy()
        df_z["date"] = df_z["Interval Start"].dt.date
        df_z["month"] = df_z["Interval Start"].dt.month
        # compute daily TB2, then average by month
        daily_tb2_z = df_z.groupby(["month", "date"])["SPP"].apply(compute_tb2).reset_index()
        daily_tb2_z.columns = ["month", "date", "tb2"]
        monthly_avg = daily_tb2_z.groupby("month")["tb2"].mean().reset_index()
        monthly_avg["zone"] = zone.replace("LZ_", "")
        monthly_avg["year"] = yr
        monthly_tb2_records.append(monthly_avg)

df_monthly_tb2 = pd.concat(monthly_tb2_records, ignore_index=True)

MONTH_LABELS = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
                7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}
df_monthly_tb2["month_label"] = df_monthly_tb2["month"].map(MONTH_LABELS)

ZONE_COLORS = {"WEST": "#d73027", "HOUSTON": "#4575b4", "NORTH": "#fdae61", "SOUTH": "#66c2a5"}

# year select
selected_year = st.selectbox("Select year", [2022, 2023, 2024, 2025], index=3, key="panel3_year")

fig3 = go.Figure()
df_yr = df_monthly_tb2[df_monthly_tb2["year"] == selected_year]

for zone in ["WEST", "HOUSTON", "NORTH", "SOUTH"]:
    df_zone = df_yr[df_yr["zone"] == zone].sort_values("month")
    fig3.add_trace(go.Scatter(
        x=df_zone["month_label"],
        y=df_zone["tb2"],
        mode="lines+markers",
        name=zone,
        line=dict(color=ZONE_COLORS[zone], width=2.5),
        marker=dict(size=6),
        hovertemplate=f"{zone}<br>%{{x}}: $%{{y:.0f}}/MWh<extra></extra>",
    ))

fig3.update_layout(
    xaxis_title="Month",
    yaxis_title="Avg Daily TB2 Spread ($/MWh)",
    height=480,
    hovermode="x unified",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
)
st.plotly_chart(fig3, use_container_width=True)

#  year-over-year comparison table
# show annual TB2 by zone with % change from 2023
st.markdown("**Annual TB2 by zone — 2022 → 2025**")
annual_zone_tb2 = df_monthly_tb2.groupby(["zone", "year"])["tb2"].mean().reset_index()
summary_rows = []
for zone in ["WEST", "HOUSTON", "NORTH", "SOUTH"]:
    row = {"Zone": zone}
    for yr in [2022, 2023, 2024, 2025]:
        val = annual_zone_tb2[(annual_zone_tb2["zone"] == zone) & (annual_zone_tb2["year"] == yr)]["tb2"]
        row[f"{yr}"] = f"${val.values[0]:.0f}" if len(val) > 0 else "—"
    v23 = annual_zone_tb2[(annual_zone_tb2["zone"] == zone) & (annual_zone_tb2["year"] == 2023)]["tb2"].values
    v25 = annual_zone_tb2[(annual_zone_tb2["zone"] == zone) & (annual_zone_tb2["year"] == 2025)]["tb2"].values
    if len(v23) > 0 and len(v25) > 0 and v23[0] != 0:
        pct = ((v25[0] - v23[0]) / v23[0]) * 100
        row["2023→2025"] = f"{pct:+.0f}%"
    else:
        row["2023→2025"] = "—"
    summary_rows.append(row)

st.dataframe(pd.DataFrame(summary_rows).set_index("Zone"), use_container_width=True)

# dynamic narrative
zone_annual = {}
for zone in ["WEST", "HOUSTON", "NORTH", "SOUTH"]:
    vals = {}
    for yr in [2023, 2025]:
        v = annual_zone_tb2[(annual_zone_tb2["zone"] == zone) & (annual_zone_tb2["year"] == yr)]["tb2"].values
        vals[yr] = v[0] if len(v) > 0 else 0
    zone_annual[zone] = vals

# find zone with steepest and shallowest decline
pct_changes = {}
for zone, vals in zone_annual.items():
    if vals[2023] != 0:
        pct_changes[zone] = ((vals[2025] - vals[2023]) / vals[2023]) * 100
steepest = min(pct_changes, key=pct_changes.get)
shallowest = max(pct_changes, key=pct_changes.get)

# find zone with highest summer peak in selected year
summer_peak = df_monthly_tb2[
    (df_monthly_tb2["year"] == selected_year) &
    (df_monthly_tb2["month"].isin([6, 7, 8, 9]))
].groupby("zone")["tb2"].max()
peak_zone = summer_peak.idxmax() if len(summer_peak) > 0 else "WEST"
peak_val = summer_peak.max() if len(summer_peak) > 0 else 0

st.markdown(f"""
In **{selected_year}**, **{peak_zone}** had the highest single-month summer TB2 spread
at **${peak_val:.0f}/MWh**. From 2023 to 2025, **{steepest}** experienced the steepest
compression ({pct_changes[steepest]:+.0f}%) while **{shallowest}** held up best
({pct_changes[shallowest]:+.0f}%).
""")


# footer

st.markdown("---")
st.markdown("""
**Data Sources**: ERCOT Day-Ahead Settlement Point Prices (2022–2025) via
[gridstatus](https://github.com/gridstatus/gridstatus) |
ERCOT Fuel Mix / Power Storage data via [GridStatus.io](https://gridstatus.io) |
ERCOT Energy Storage Resources (ESR) data via [gridstatus](https://github.com/gridstatus/gridstatus)

**References**:
[McKinsey: How US battery operators can navigate a transitioning energy market](https://www.mckinsey.com/industries/energy-and-materials/our-insights/blog/how-us-battery-operators-can-navigate-a-transitioning-energy-market) |
[EIA: Solar capacity additions are changing the shape of daily electricity supply in Texas](https://www.eia.gov/todayinenergy/detail.php?id=61783) |
[Modo Energy: TB Price Spreads Explainer](https://modoenergy.com/research/en/top-bottom-tb-price-spreads-revenue-benchmark-us-iso-explainer) |
[Modo Energy: Ten key drivers of lower BESS revenues in 2024](https://modoenergy.com/research/ercot-battery-energy-storage-systems-revenues-top-ten-key-drivers-buildout-capacity-ancillary-services-day-ahead-real-time-solar-generation-power-prices-2024) |
[Amperon: The Rise of the Duck Curve in ERCOT](https://www.amperon.co/blog/the-rise-of-the-duck-curve-in-ercot-a-shift-in-net-demand-peak-and-the-future-of-solar-power-integration)

**Built by** Hannah Kamen | April 2026
""")
