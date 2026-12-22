import json
import sqlite3
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import shap
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"
ARTIFACTS_DIR = PROJECT_ROOT / "models" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "xgboost_model.joblib"
FEATURES_PATH = ARTIFACTS_DIR / "features.json"

st.title("⚠️ Anomaly detection")
st.caption("Find unusual consumption values and explain them")


@st.cache_data(ttl=300)
def load_data():
    if not DATABASE_PATH.exists():
        return pd.DataFrame()
    with sqlite3.connect(DATABASE_PATH) as connection:
        df = pd.read_sql_query(
            "SELECT * FROM v_ml_ready ORDER BY date_heure DESC LIMIT 2000", connection
        )
    if not df.empty:
        df["date_heure"] = pd.to_datetime(df["date_heure"], errors="coerce")
        df = df.dropna(subset=["date_heure", "conso_mw"])
        df = df.sort_values("date_heure").reset_index(drop=True)
    return df


df = load_data()
if df.empty:
    st.warning("No data available in v_ml_ready.")
    st.stop()

st.subheader("Detection settings")
threshold = st.slider("Absolute Z-score threshold", min_value=1.0, max_value=4.0, value=2.0, step=0.1)

mean_consumption = df["conso_mw"].mean()
std_consumption = df["conso_mw"].std()
if pd.isna(std_consumption) or std_consumption == 0:
    st.warning("The data does not vary enough to calculate a Z-score.")
    st.stop()

df["z_score"] = (df["conso_mw"] - mean_consumption) / std_consumption
df["anomaly"] = df["z_score"].abs() > threshold
nb_anomalies = int(df["anomaly"].sum())
percentage = nb_anomalies / len(df) * 100

col1, col2, col3 = st.columns(3)
col1.metric("Hours analysed", f"{len(df):,}")
col2.metric("Anomalies found", f"{nb_anomalies:,}")
col3.metric("Share of anomalies", f"{percentage:.2f} %")

st.divider()
st.subheader("Consumption over time")
fig = px.scatter(
    df, x="date_heure", y="conso_mw", color="anomaly",
    color_discrete_map={True: "red", False: "steelblue"},
    hover_data=["z_score"],
    title="Electricity consumption and anomalies",
    labels={"date_heure": "Date", "conso_mw": "Consumption (MW)", "anomaly": "Anomaly"},
)
st.plotly_chart(fig, width="stretch")

st.divider()
st.subheader("Anomalies found")
anomalies_df = df[df["anomaly"]].sort_values("z_score", key=lambda values: values.abs(), ascending=False)

if anomalies_df.empty:
    st.success("No anomaly found with this threshold.")
else:
    st.dataframe(
        anomalies_df[["date_heure", "conso_mw", "z_score"]].rename(
            columns={"date_heure": "Date", "conso_mw": "Consumption (MW)", "z_score": "Z-score"}),
        width="stretch",
    )

st.divider()
st.subheader("🔍 SHAP explanation")

if anomalies_df.empty:
    st.info("There is no anomaly to explain.")
elif not MODEL_PATH.exists() or not FEATURES_PATH.exists():
    st.info("XGBoost model or feature list not found. Train the model first.")
else:
    with open(FEATURES_PATH, encoding="utf-8") as file:
        features = json.load(file)
    missing = [feature for feature in features if feature not in anomalies_df.columns]

    if missing:
        st.error(f"Missing features: {missing}")
    else:
        selected_index = st.selectbox(
            "Select an anomaly",
            options=anomalies_df.index.tolist(),
            format_func=lambda index: (
                f"{anomalies_df.loc[index, 'date_heure']} — "
                f"{anomalies_df.loc[index, 'conso_mw']:.0f} MW"
            ),
        )
        if st.button("Explain this value"):
            try:
                model = joblib.load(MODEL_PATH)
                X_selected = anomalies_df.loc[[selected_index], features]
                shap_values = shap.TreeExplainer(model)(X_selected)
                plt.figure()
                shap.plots.waterfall(shap_values[0], max_display=10, show=False)
                st.pyplot(plt.gcf())
                plt.close("all")
                st.caption("SHAP values explain the model's prediction, "
                           "not the real cause of the anomaly.")
            except Exception as error:
                st.error(f"Could not create the SHAP explanation: {error}")
