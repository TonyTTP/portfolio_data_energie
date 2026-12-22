import streamlit as st
import pandas as pd 
import plotly.express as px 
from pathlib import Path 

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_DIR  = PROJECT_ROOT / "models" / "artifacts"
XGB_PATH = ARTIFACTS_DIR / "xgboost_predictions.csv"
PROPHET_TEST_PATH = ARTIFACTS_DIR / "prophet_test_predictions.csv"
PROPHET_FUTURE_PATH = ARTIFACTS_DIR / "prophet_future_forecast.csv"

st.title("Prévisions de consommation électrique")
st.caption("Analyse des prévisions XGBoost et Prophet")

@st.cache_data(ttl=300)
def load_csv(path):
    if not path.exists():
        return pd.DataFrame()
    else:
        return pd.read_csv(path)


xgb_df = load_csv(XGB_PATH)

prophet_test_df = load_csv(PROPHET_TEST_PATH)

prophet_future_df = load_csv(PROPHET_FUTURE_PATH)

tab1, tab2, tab3 = st.tabs([
    "XGBoost",
    "Prophet",
    "Prévisions futures"
])

with tab1:
    st.subheader("Prédictions XGBoost")
    if xgb_df.empty:
        st.warning(
            "Prédictions XGBoost introuvables. "
            "Lance models.train_xgboost."
        )
    else:
        xgb_df["date_heure"] = pd.to_datetime(xgb_df["date_heure"],errors="coerce")

        fig_xgb = px.line(
            xgb_df,
            x="date_heure",
            y=["actual", "prediction"],
            title="Valeurs réelles vs prédictions XGBoost",
            labels={
                "value": "Consommation (MW)",
                "date_heure": "Date",
                "variable": "Série"
            }
        )

        st.plotly_chart(
            fig_xgb,
            width="stretch"
        )

        mae = (xgb_df["actual"] - xgb_df["prediction"]).abs().mean()
        rmse = ((xgb_df["actual"] - xgb_df["prediction"]) ** 2).mean() ** 0.5

        col1, col2 = st.columns(2)
        col1.metric("MAE", f"{mae:,.0f} MW")

        col2.metric( "RMSE",f"{rmse:,.0f} MW" )

with tab2:

    st.subheader("Evaluation Prophet")
    if prophet_test_df.empty:
        st.warning("Prédictions de test Prophet introuvables.")

    else:
        prophet_test_df["ds"] = pd.to_datetime(prophet_test_df["ds"],errors="coerce")

        fig_prophet = px.line(
            prophet_test_df,
            x="ds",
            y=["actual", "prediction"],
            title="Valeurs réelles vs prévisions Prophet",
            labels={
                "value": "Consommation (MW)",
                "ds": "Date",
                "variable": "Série"
            }
        )

        st.plotly_chart(
            fig_prophet,
            width="stretch"
        )

        mae = (prophet_test_df["actual"]- prophet_test_df["prediction"]).abs().mean()

        rmse = (
            (
                prophet_test_df["actual"]
                - prophet_test_df["prediction"]
            ) ** 2
        ).mean() ** 0.5

        col1, col2 = st.columns(2)

        col1.metric("MAE",f"{mae:,.0f} MW")

        col2.metric("RMSE",f"{rmse:,.0f} MW")


# =====================================================
# PREVISIONS FUTURES
# =====================================================

with tab3:

    st.subheader("Prévisions des prochaines heures")

    if prophet_future_df.empty:

        st.warning(
            "Prévisions futures introuvables. "
            "Lance models.forecast_prophet."
        )

    else:

        prophet_future_df["ds"] = pd.to_datetime(
            prophet_future_df["ds"],
            errors="coerce"
        )

        fig_future = px.line(
            prophet_future_df,
            x="ds",
            y="yhat",
            title="Prévision de consommation électrique",
            labels={
                "ds": "Date",
                "yhat": "Consommation prévue (MW)"
            }
        )

        fig_future.add_scatter(
            x=prophet_future_df["ds"],
            y=prophet_future_df["yhat_upper"],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            name="Limite supérieure"
        )

        fig_future.add_scatter(
            x=prophet_future_df["ds"],
            y=prophet_future_df["yhat_lower"],
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            name="Intervalle estimé"
        )

        st.plotly_chart(
            fig_future,
            width="stretch"
        )

        st.dataframe(
            prophet_future_df,
            width="stretch"
        )
