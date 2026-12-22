import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_DIR = PROJECT_ROOT / "models" / "artifacts"
XGB_PATH = ARTIFACTS_DIR / "xgboost_predictions.csv"
PROPHET_TEST_PATH = ARTIFACTS_DIR / "prophet_test_predictions.csv"
PROPHET_FUTURE_PATH = ARTIFACTS_DIR / "prophet_future_forecast.csv"
SERIES_NAMES = {"actual": "Actual", "prediction": "Predicted"}

st.title("🔮 Electricity consumption forecasts")
st.caption("XGBoost and Prophet forecasts")


@st.cache_data(ttl=300)
def load_csv(path):
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def show_test_results(df, date_column, model_name):
    """Actual vs predicted chart, then MAE and RMSE."""
    df[date_column] = pd.to_datetime(df[date_column], errors="coerce")
    chart_df = df.rename(columns=SERIES_NAMES)
    fig = px.line(
        chart_df, x=date_column, y=list(SERIES_NAMES.values()),
        title=f"Actual vs predicted values — {model_name}",
        labels={"value": "Consumption (MW)", date_column: "Date", "variable": "Series"},
    )
    st.plotly_chart(fig, width="stretch")

    error = df["actual"] - df["prediction"]
    col1, col2 = st.columns(2)
    col1.metric("MAE", f"{error.abs().mean():,.0f} MW")
    col2.metric("RMSE", f"{(error ** 2).mean() ** 0.5:,.0f} MW")


xgb_df = load_csv(XGB_PATH)
prophet_test_df = load_csv(PROPHET_TEST_PATH)
prophet_future_df = load_csv(PROPHET_FUTURE_PATH)

tab1, tab2, tab3 = st.tabs(["XGBoost", "Prophet", "Future forecast"])

with tab1:
    st.subheader("XGBoost predictions")
    if xgb_df.empty:
        st.warning("XGBoost predictions not found. Run models/train_xgboost.py.")
    else:
        show_test_results(xgb_df, "date_heure", "XGBoost")

with tab2:
    st.subheader("Prophet evaluation")
    if prophet_test_df.empty:
        st.warning("Prophet test predictions not found. Run models/forecast_prophet.py.")
    else:
        show_test_results(prophet_test_df, "ds", "Prophet")

with tab3:
    st.subheader("Forecast for the next hours")
    if prophet_future_df.empty:
        st.warning("Future forecast not found. Run models/forecast_prophet.py.")
    else:
        prophet_future_df["ds"] = pd.to_datetime(prophet_future_df["ds"], errors="coerce")
        fig_future = px.line(
            prophet_future_df, x="ds", y="yhat",
            title="Electricity consumption forecast",
            labels={"ds": "Date", "yhat": "Forecast consumption (MW)"},
        )
        fig_future.add_scatter(
            x=prophet_future_df["ds"], y=prophet_future_df["yhat_upper"],
            mode="lines", line=dict(width=0), showlegend=False, name="Upper bound",
        )
        fig_future.add_scatter(
            x=prophet_future_df["ds"], y=prophet_future_df["yhat_lower"],
            mode="lines", line=dict(width=0), fill="tonexty", name="95 % confidence interval",
        )
        st.plotly_chart(fig_future, width="stretch")
        st.dataframe(prophet_future_df, width="stretch")
