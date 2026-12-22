import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"
COUNTRY_NAMES = {"France": "France", "Allemagne": "Germany", "Espagne": "Spain"}

st.title("🇪🇺 European energy comparison")
st.caption("Electricity demand compared with ENTSO-E data")


@st.cache_data(ttl=600)
def load_europe_data():
    if not DATABASE_PATH.exists():
        return pd.DataFrame()
    with sqlite3.connect(DATABASE_PATH) as connection:
        try:
            df = pd.read_sql_query(
                """SELECT date_heure, pays, load_mw
                   FROM entsoe_load
                   WHERE load_mw IS NOT NULL
                   ORDER BY date_heure""",
                connection,
            )
        except Exception:
            return pd.DataFrame()
    if not df.empty:
        df["date_heure"] = pd.to_datetime(df["date_heure"], errors="coerce")
        df["load_mw"] = pd.to_numeric(df["load_mw"], errors="coerce")
        df["pays"] = df["pays"].replace(COUNTRY_NAMES)
        df = df.dropna(subset=["date_heure", "pays", "load_mw"])
    return df


df = load_europe_data()
if df.empty:
    st.warning("No European data available. Check your ENTSO-E pipeline and API key.")
    st.stop()

countries = sorted(df["pays"].unique().tolist())
selected_countries = st.multiselect("Select countries", options=countries, default=countries)
if not selected_countries:
    st.info("Select at least one country.")
    st.stop()

filtered_df = df[df["pays"].isin(selected_countries)].copy()

st.subheader("Key figures by country")
country_kpis = (
    filtered_df.groupby("pays")["load_mw"]
    .agg(["mean", "max", "min"])
    .reset_index()
)
country_kpis.columns = ["Country", "Average demand (MW)", "Maximum (MW)", "Minimum (MW)"]

columns = st.columns(len(country_kpis))
for column, (_, row) in zip(columns, country_kpis.iterrows()):
    column.metric(row["Country"], f"{row['Average demand (MW)']:,.0f} MW")

st.divider()
st.subheader("Average demand by country")
fig_average = px.bar(country_kpis, x="Country", y="Average demand (MW)", color="Country",
                     title="Average electricity demand")
st.plotly_chart(fig_average, width="stretch")

st.divider()
st.subheader("Demand over time")
fig_evolution = px.line(
    filtered_df, x="date_heure", y="load_mw", color="pays",
    title="Electricity demand over time",
    labels={"date_heure": "Date", "load_mw": "Demand (MW)", "pays": "Country"},
)
st.plotly_chart(fig_evolution, width="stretch")

st.divider()
st.subheader("Comparison table")
st.dataframe(country_kpis, width="stretch")
with st.expander("Show detailed data"):
    st.dataframe(filtered_df, width="stretch")
