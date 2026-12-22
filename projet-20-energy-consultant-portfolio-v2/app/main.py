# app/main.py

import streamlit as st
import sqlite3
import pandas as pd

from pathlib import Path


# =====================================================
# CONFIGURATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"


st.set_page_config(
    page_title="Energy Platform | Portfolio v2",
    page_icon="⚡",
    layout="wide"
)


# =====================================================
# CHARGEMENT DES DONNEES
# =====================================================

@st.cache_data(ttl=300)
def load_kpis():

    if not DATABASE_PATH.exists():
        return None

    with sqlite3.connect(DATABASE_PATH) as connection:

        try:
            df = pd.read_sql_query(
                "SELECT * FROM v_kpis_td20",
                connection
            )

        except Exception:
            return None

    if df.empty:
        return None

    return df.iloc[0]


# =====================================================
# HEADER
# =====================================================

st.title("⚡ Global Energy Platform")

st.caption(
    "Plateforme d'analyse, de prévision et de monitoring énergétique"
)

st.markdown(
    """
    Cette plateforme rassemble les données énergétiques françaises
    et européennes pour analyser la consommation, comparer les pays,
    anticiper la demande électrique et suivre les modèles de Machine Learning.
    """
)

st.divider()


# =====================================================
# KPI
# =====================================================

st.subheader("📊 Indicateurs énergétiques")

kpis = load_kpis()

if kpis is None:

    st.warning(
        "Les indicateurs ne sont pas encore disponibles. "
        "Vérifie que le pipeline de données et les vues SQL ont été exécutés."
    )

else:

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Consommation moyenne",
        f"{kpis['conso_moy']:,.0f} MW"
        if pd.notna(kpis["conso_moy"]) else "N/A"
    )

    col2.metric(
        "Consommation maximale",
        f"{kpis['conso_max']:,.0f} MW"
        if pd.notna(kpis["conso_max"]) else "N/A"
    )

    col3.metric(
        "Part moyenne EnR",
        f"{kpis['part_enr_moy']:.1f} %"
        if pd.notna(kpis["part_enr_moy"]) else "N/A"
    )

    col4.metric(
        "Intensité carbone moyenne",
        f"{kpis['co2_moyen']:.1f} gCO2/kWh"
        if pd.notna(kpis["co2_moyen"]) else "N/A"
    )

st.divider()


# =====================================================
# PRESENTATION DES PAGES
# =====================================================

st.subheader("🗺️ Navigation")

col1, col2 = st.columns(2)

with col1:

    st.markdown(
        """
        ### 📊 Dashboard

        Analyse du mix énergétique français :
        consommation, production et indicateurs clés.

        ### 🇪🇺 Europe

        Comparaison de la demande électrique
        entre la France, l'Allemagne et l'Espagne.
        """

    )

    st.markdown(
        """
        ### 🔮 Prévisions

        Prévisions de consommation avec XGBoost
        et Prophet.
        """
    )

with col2:

    st.markdown(
        """
        ### ⚠️ Anomalies

        Détection des valeurs inhabituelles
        et interprétation avec SHAP.

        ### 🔬 MLOps

        Suivi des expériences, comparaison
        et gestion des modèles ML.
        """
    )


# =====================================================
# INFORMATIONS TECHNIQUES
# =====================================================

st.divider()

st.subheader("🛠️ Architecture technique")

st.markdown(
    """
    | Composant | Technologie |
    |---|---|
    | Données France | RTE API |
    | Données Europe | ENTSO-E |
    | Météo | Open-Meteo |
    | Stockage | SQLite |
    | Machine Learning | XGBoost, Prophet |
    | Interprétabilité | SHAP |
    | Suivi ML | MLflow |
    | Interface | Streamlit |
    """
)

st.caption(
    "TD20 — Global Energy Platform | Portfolio Data Énergie"
)