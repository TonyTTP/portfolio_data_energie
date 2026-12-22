import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"
st.title("📊 Dashboard énergétique — France")
st.caption("Analyse de la consommation et de la production électrique française")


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
    st.warning("Aucune donnée disponible. Exécute le pipeline de données puis les vues SQL.")
    st.stop()

st.sidebar.header("Filtres")
min_date = df["date_heure"].min().date()
max_date = df["date_heure"].max().date()
date_range = st.sidebar.date_input(
    "Période d'analyse",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Sélectionne une date de début et une date de fin.")
    st.stop()
start_date, end_date = date_range
if start_date > end_date:
    st.error("La date de début doit précéder la date de fin.")
    st.stop()

filtered_df = df[
    (df["date_heure"].dt.date >= start_date)
    & (df["date_heure"].dt.date <= end_date)
].copy()
if filtered_df.empty:
    st.warning("Aucune donnée pour cette période.")
    st.stop()

st.subheader("Indicateurs clés")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Consommation moyenne", f"{filtered_df['consommation'].mean():,.0f} MW")
col2.metric("Consommation maximale", f"{filtered_df['consommation'].max():,.0f} MW")
col3.metric(
    "Part moyenne EnR",
    f"{filtered_df['part_enr_pct'].mean():.1f} %"
    if filtered_df["part_enr_pct"].notna().any() else "N/A",
)
col4.metric(
    "Température moyenne",
    f"{filtered_df['temperature'].mean():.1f} °C"
    if filtered_df["temperature"].notna().any() else "N/A",
)

st.divider()
st.subheader("⚡ Évolution de la consommation")
fig_consumption = px.line(
    filtered_df, x="date_heure", y="consommation",
    title="Consommation électrique française",
    labels={"date_heure": "Date", "consommation": "Consommation (MW)"},
)
st.plotly_chart(fig_consumption, width="stretch")

st.divider()
st.subheader("Mix énergétique")
production_columns = ["nucleaire", "eolien", "solaire", "hydraulique", "bioenergies"]
available_columns = [column for column in production_columns if column in filtered_df.columns]
mix = filtered_df[available_columns].mean().reset_index()
mix.columns = ["filiere", "production_moyenne"]
mix = mix.dropna()

if mix.empty:
    st.info("Les données de production ne sont pas disponibles.")
else:
    fig_mix = px.pie(mix, names="filiere", values="production_moyenne",
                     title="Répartition moyenne de la production par filière")
    st.plotly_chart(fig_mix, width="stretch")

st.divider()
st.subheader("🌡️ Influence de la température")
meteo_df = filtered_df.dropna(subset=["temperature", "consommation"])
if meteo_df.empty:
    st.info("Les données météo ne sont pas disponibles.")
else:
    fig_meteo = px.scatter(
        meteo_df, x="temperature", y="consommation", trendline="ols",
        title="Température et consommation électrique",
        labels={"temperature": "Température (°C)", "consommation": "Consommation (MW)"},
    )
    st.plotly_chart(fig_meteo, width="stretch")

with st.expander("Afficher les données"):
    st.dataframe(filtered_df, width="stretch")
