import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import joblib
import shap

import matplotlib.pyplot as plt

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"
ARTIFACTS_DIR = PROJECT_ROOT / "models" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "xgboost_model.joblib"
FEATURES_PATH = ARTIFACTS_DIR / "features.json"
st.title(" Détection des anomalies")

st.caption("Identification des consommations inhabituelles et diagnostic explicatif")

@st.cache_data(ttl=300)
def load_data():

    if not DATABASE_PATH.exists():
        return pd.DataFrame()

    with sqlite3.connect(DATABASE_PATH) as connection:

        df = pd.read_sql_query(
            """
            SELECT *
            FROM v_ml_ready
            ORDER BY date_heure DESC
            LIMIT 2000
            """,
            connection
        )

    if not df.empty:

        df["date_heure"] = pd.to_datetime(
            df["date_heure"],
            errors="coerce"
        )

        df = df.dropna(
            subset=["date_heure", "conso_mw"]
        )

        df = df.sort_values(
            "date_heure"
        ).reset_index(drop=True)

    return df


df = load_data()

if df.empty:

    st.warning("Aucune donnée disponible dans v_ml_ready.")
    st.stop()

st.subheader("Paramétrage de la détection")

threshold = st.slider(
    "Seuil absolu du Z-score",
    min_value=1.0,
    max_value=4.0,
    value=2.0,
    step=0.1
)

mean_consumption = df["conso_mw"].mean()
std_consumption = df["conso_mw"].std()
if pd.isna(std_consumption) or std_consumption == 0:

    st.warning(
        "La dispersion des données est insuffisante pour calculer le Z-score."
    )

    st.stop()


df["z_score"] = (
    df["conso_mw"] - mean_consumption
) / std_consumption

df["anomalie"] = (
    df["z_score"].abs() > threshold
)

nb_anomalies = int(
    df["anomalie"].sum()
)

percentage = (
    nb_anomalies / len(df)
) * 100

col1, col2, col3 = st.columns(3)

col1.metric(
    "Observations analysées",
    f"{len(df):,}"
)

col2.metric(
    "Anomalies détectées",
    f"{nb_anomalies:,}"
)

col3.metric(
    "Part des anomalies",
    f"{percentage:.2f} %"
)

st.divider()

st.subheader("Evolution de la consommation")

fig = px.scatter(
    df,
    x="date_heure",
    y="conso_mw",
    color="anomalie",
    color_discrete_map={
        True: "red",
        False: "steelblue"
    },
    hover_data=["z_score"],
    title="Consommation électrique et anomalies",
    labels={
        "date_heure": "Date",
        "conso_mw": "Consommation (MW)",
        "anomalie": "Anomalie"
    }
)

st.plotly_chart(
    fig,
    width="stretch"
)

st.divider()

st.subheader("Anomalies détectées")

anomalies_df = (
    df[df["anomalie"]]
    .sort_values(
        "z_score",
        key=lambda values: values.abs(),
        ascending=False
    )
)

if anomalies_df.empty:

    st.success(
        "Aucune anomalie détectée avec ce seuil."
    )

else:

    st.dataframe(
        anomalies_df[
            [
                "date_heure",
                "conso_mw",
                "z_score"
            ]
        ],
        width="stretch"
    )

st.divider()

st.subheader("🔍 Diagnostic SHAP")

if anomalies_df.empty:

    st.info(
        "Aucune anomalie à expliquer."
    )

elif not MODEL_PATH.exists() or not FEATURES_PATH.exists():

    st.info(
        "Modèle XGBoost ou liste de variables introuvable. "
        "Exécute d'abord l'entraînement."
    )

else:

    import json

    with open(
        FEATURES_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        features = json.load(file)

    missing = [
        feature
        for feature in features
        if feature not in anomalies_df.columns
    ]

    if missing:

        st.error(
            f"Variables manquantes : {missing}"
        )

    else:

        selected_index = st.selectbox(
            "Sélectionner une anomalie",
            options=anomalies_df.index.tolist(),
            format_func=lambda index: (
                f"{anomalies_df.loc[index, 'date_heure']} — "
                f"{anomalies_df.loc[index, 'conso_mw']:.0f} MW"
            )
        )

        if st.button("Expliquer cette observation"):

            try:

                model = joblib.load(
                    MODEL_PATH
                )

                X_selected = anomalies_df.loc[
                    [selected_index],
                    features
                ]

                explainer = shap.TreeExplainer(
                    model
                )

                shap_values = explainer(
                    X_selected
                )

                fig_shap = plt.figure()

                shap.plots.waterfall(
                    shap_values[0],
                    max_display=10,
                    show=False
                )

                st.pyplot(
                    plt.gcf()
                )

                plt.close("all")

                st.caption(
                    "Les contributions SHAP expliquent la prédiction "
                    "du modèle, et non la cause réelle de l'anomalie."
                )

            except Exception as error:

                st.error(
                    f"Impossible de produire le diagnostic SHAP : {error}"
                )