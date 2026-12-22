import streamlit as st
import sqlite3
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"

st.set_page_config(page_title="Energy Platform | Portfolio v2", page_icon="⚡", layout="wide")


@st.cache_data(ttl=300)
def load_kpis():
    if not DATABASE_PATH.exists():
        return None
    with sqlite3.connect(DATABASE_PATH) as connection:
        try:
            df = pd.read_sql_query("SELECT * FROM v_kpis_td20", connection)
        except Exception:
            return None
    if df.empty:
        return None
    return df.iloc[0]


st.title("⚡ Global Energy Platform")
st.caption("Energy analysis, forecasting and monitoring platform")
st.markdown(
    """
    This platform brings together French and European energy data to analyse
    electricity consumption, compare countries, forecast demand and
    monitor machine learning models.
    """
)
st.divider()

st.subheader("📊 Key energy figures")
kpis = load_kpis()

if kpis is None:
    st.warning("Key figures are not available yet. "
               "Make sure the data pipeline and the SQL views have been run.")
else:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Average consumption",
                f"{kpis['conso_moy']:,.0f} MW" if pd.notna(kpis["conso_moy"]) else "N/A")
    col2.metric("Peak consumption",
                f"{kpis['conso_max']:,.0f} MW" if pd.notna(kpis["conso_max"]) else "N/A")
    col3.metric("Average renewable share",
                f"{kpis['part_enr_moy']:.1f} %" if pd.notna(kpis["part_enr_moy"]) else "N/A")
    col4.metric("Average carbon intensity",
                f"{kpis['co2_moyen']:.1f} gCO2/kWh" if pd.notna(kpis["co2_moyen"]) else "N/A")

st.divider()
st.subheader("🗺️ Navigation")
col1, col2 = st.columns(2)

with col1:
    st.markdown(
        """
        ### 📊 Dashboard
        French energy mix: consumption, production and key figures.

        ### 🇪🇺 Europe
        Electricity demand in France, Germany and Spain.

        ### 🔮 Forecasts
        Consumption forecasts with XGBoost and Prophet.
        """
    )

with col2:
    st.markdown(
        """
        ### ⚠️ Anomalies
        Detection of unusual values, explained with SHAP.

        ### 🔬 MLOps
        Experiment tracking, model comparison and model registry.
        """
    )

st.divider()
st.subheader("🛠️ Tech stack")
st.markdown(
    """
    | Component | Technology |
    |---|---|
    | French data | RTE API |
    | European data | ENTSO-E |
    | Weather | Open-Meteo |
    | Storage | SQLite |
    | Machine learning | XGBoost, Prophet |
    | Explainability | SHAP |
    | ML tracking | MLflow |
    | Interface | Streamlit |
    """
)
st.caption("Project 20 — Global Energy Platform | Energy Data Portfolio")
