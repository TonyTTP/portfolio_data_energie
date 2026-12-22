import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"
SOURCE_NAMES = {
    "nucleaire": "Nuclear",
    "eolien": "Wind",
    "solaire": "Solar",
    "hydraulique": "Hydro",
    "bioenergies": "Bioenergy",
}

st.title("📊 Energy Dashboard — France")
st.caption("French electricity consumption and production")


@st.cache_data(ttl=300)
def load_dashboard_data():
    if not DATABASE_PATH.exists():
        return pd.DataFrame()
    with sqlite3.connect(DATABASE_PATH) as connection:
        df = pd.read_sql_query("SELECT * FROM v_dashboard_td20 ORDER BY date_heure", connection)
    if not df.empty:
        df["date_heure"] = pd.to_datetime(df["date_heure"], errors="coerce")
        df = df.dropna(subset=["date_heure"])
    return df


df = load_dashboard_data()
if df.empty:
    st.warning("No data available. Run the data pipeline, then the SQL views.")
    st.stop()

st.sidebar.header("Filters")
min_date = df["date_heure"].min().date()
max_date = df["date_heure"].max().date()
date_range = st.sidebar.date_input(
    "Analysis period",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Select a start date and an end date.")
    st.stop()
start_date, end_date = date_range
if start_date > end_date:
    st.error("The start date must be before the end date.")
    st.stop()

filtered_df = df[
    (df["date_heure"].dt.date >= start_date)
    & (df["date_heure"].dt.date <= end_date)
].copy()
if filtered_df.empty:
    st.warning("No data for this period.")
    st.stop()

st.subheader("Key figures")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Average consumption", f"{filtered_df['consommation'].mean():,.0f} MW")
col2.metric("Peak consumption", f"{filtered_df['consommation'].max():,.0f} MW")
col3.metric(
    "Average renewable share",
    f"{filtered_df['part_enr_pct'].mean():.1f} %"
    if filtered_df["part_enr_pct"].notna().any() else "N/A",
)
col4.metric(
    "Average temperature",
    f"{filtered_df['temperature'].mean():.1f} °C"
    if filtered_df["temperature"].notna().any() else "N/A",
)

st.divider()
st.subheader("⚡ Consumption over time")
fig_consumption = px.line(
    filtered_df, x="date_heure", y="consommation",
    title="French electricity consumption",
    labels={"date_heure": "Date", "consommation": "Consumption (MW)"},
)
st.plotly_chart(fig_consumption, width="stretch")

st.divider()
st.subheader("Energy mix")
available_columns = [column for column in SOURCE_NAMES if column in filtered_df.columns]
mix = filtered_df[available_columns].mean().reset_index()
mix.columns = ["source", "average_production"]
mix["source"] = mix["source"].map(SOURCE_NAMES)
mix = mix.dropna()

if mix.empty:
    st.info("Production data is not available.")
else:
    fig_mix = px.pie(mix, names="source", values="average_production",
                     title="Average production by energy source")
    st.plotly_chart(fig_mix, width="stretch")

st.divider()
st.subheader("🌡️ Effect of temperature")
meteo_df = filtered_df.dropna(subset=["temperature", "consommation"])
if meteo_df.empty:
    st.info("Weather data is not available.")
else:
    fig_meteo = px.scatter(
        meteo_df, x="temperature", y="consommation", trendline="ols",
        title="Temperature and electricity consumption",
        labels={"temperature": "Temperature (°C)", "consommation": "Consumption (MW)"},
    )
    st.plotly_chart(fig_meteo, width="stretch")

with st.expander("Show the data"):
    st.dataframe(filtered_df, width="stretch")
