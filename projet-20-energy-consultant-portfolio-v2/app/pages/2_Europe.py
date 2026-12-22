import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"

st.title("🇪🇺 Comparaison énergétique européenne")
st.caption("Comparaison de la demande électrique à partir des données ENTSO-E")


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
        df = df.dropna(subset=["date_heure", "pays", "load_mw"])
    return df


df = load_europe_data()
if df.empty:
    st.warning("Aucune donnée européenne disponible. Vérifie ton pipeline ENTSO-E.")
    st.stop()

countries = sorted(df["pays"].unique().tolist())
selected_countries = st.multiselect("Sélectionner les pays", options=countries, default=countries)
if not selected_countries:
    st.info("Sélectionne au moins un pays.")
    st.stop()

filtered_df = df[df["pays"].isin(selected_countries)].copy()

st.subheader("Indicateurs comparatifs")
country_kpis = (
    filtered_df.groupby("pays")["load_mw"]
    .agg(["mean", "max", "min"])
    .reset_index()
)
country_kpis.columns = ["Pays", "Consommation moyenne (MW)", "Maximum (MW)", "Minimum (MW)"]

columns = st.columns(len(country_kpis))
for column, (_, row) in zip(columns, country_kpis.iterrows()):
    column.metric(row["Pays"], f"{row['Consommation moyenne (MW)']:,.0f} MW")

st.divider()
st.subheader("Consommation moyenne par pays")
fig_average = px.bar(country_kpis, x="Pays", y="Consommation moyenne (MW)", color="Pays",
                     title="Demande électrique moyenne")
st.plotly_chart(fig_average, width="stretch")

st.divider()
st.subheader("Évolution de la demande")
fig_evolution = px.line(
    filtered_df, x="date_heure", y="load_mw", color="pays",
    title="Évolution de la consommation électrique",
    labels={"date_heure": "Date", "load_mw": "Consommation (MW)", "pays": "Pays"},
)
st.plotly_chart(fig_evolution, width="stretch")

st.divider()
st.subheader("Données comparatives")
st.dataframe(country_kpis, width="stretch")
with st.expander("Afficher les données détaillées"):
    st.dataframe(filtered_df, width="stretch")
