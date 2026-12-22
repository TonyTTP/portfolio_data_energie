from pathlib import Path

import mlflow
import pandas as pd
import plotly.express as px
import streamlit as st
from mlflow.tracking import MlflowClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MLFLOW_DB = PROJECT_ROOT / "mlflow.db"
TRACKING_URI = f"sqlite:///{MLFLOW_DB.as_posix()}"
EXPERIMENT_NAME = "td20-energy"
MODEL_NAME = "td20-energy-xgb"
METRICS = ["metrics.rmse", "metrics.mae", "metrics.r2", "metrics.mape"]

st.title("🔬 MLOps — Model monitoring")
st.caption("Experiment tracking, performance comparison and model versions")


@st.cache_resource
def get_mlflow_client():
    mlflow.set_tracking_uri(TRACKING_URI)
    return MlflowClient(tracking_uri=TRACKING_URI)


@st.cache_data(ttl=60)
def load_runs(experiment_id):
    return mlflow.search_runs(experiment_ids=[experiment_id], order_by=["start_time DESC"])


if not MLFLOW_DB.exists():
    st.warning("The MLflow database was not found. Train a model first.")
    st.stop()

try:
    client = get_mlflow_client()
    experiment = client.get_experiment_by_name(EXPERIMENT_NAME)
except Exception as error:
    st.error(f"Could not connect to MLflow: {error}")
    st.stop()

if experiment is None:
    st.warning("No experiment has been recorded yet.")
    st.stop()

runs = load_runs(experiment.experiment_id)
if runs.empty:
    st.warning("There is no run in this experiment.")
    st.stop()

st.subheader("Overview")
col1, col2, col3 = st.columns(3)
col1.metric("Number of runs", len(runs))
col2.metric("Successful runs", int((runs["status"] == "FINISHED").sum()))
col3.metric("Failed runs", int((runs["status"] == "FAILED").sum()))

st.divider()
st.subheader("Training history")
display_columns = [column for column in ["run_id", "status", "start_time"] + METRICS
                   if column in runs.columns]
st.dataframe(runs[display_columns], width="stretch")

st.divider()
st.subheader("Performance comparison")
metric_columns = [column for column in METRICS if column in runs.columns]
successful = runs[runs["status"] == "FINISHED"].copy()

if not successful.empty and metric_columns:
    selected_metric = st.selectbox(
        "Metric to compare",
        options=metric_columns,
        format_func=lambda value: value.replace("metrics.", "").upper(),
    )
    comparison = successful[["run_id", selected_metric]].dropna()
    comparison = comparison.rename(columns={selected_metric: "Value"})
    comparison["run_id"] = comparison["run_id"].str[:8]
    metric_name = selected_metric.replace("metrics.", "").upper()
    fig = px.bar(comparison, x="run_id", y="Value", title=f"Runs compared — {metric_name}",
                 labels={"run_id": "Run", "Value": metric_name})
    st.plotly_chart(fig, width="stretch")
else:
    st.info("No metric available for comparison.")

st.divider()
st.subheader("Model registry")
try:
    versions = client.search_model_versions(filter_string=f"name='{MODEL_NAME}'")
    if versions:
        versions_df = pd.DataFrame([{
            "Model": version.name,
            "Version": version.version,
            "Status": version.status,
            "Run ID": version.run_id,
            "Created": pd.to_datetime(version.creation_timestamp, unit="ms"),
        } for version in versions])
        st.dataframe(versions_df, width="stretch")
    else:
        st.info("No model version has been registered.")
except Exception as error:
    st.info(f"Registry not available: {error}")

st.divider()
st.subheader("🏆 Champion model")
try:
    champion = client.get_model_version_by_alias(name=MODEL_NAME, alias="champion")
    col1, col2 = st.columns(2)
    col1.metric("Champion version", champion.version)
    col2.metric("Status", champion.status)
    st.write("Linked run:", champion.run_id)
except Exception:
    st.info("No model has been named champion yet. "
            "You can give a model this alias after checking its results.")

st.divider()
st.subheader("Run details")
run_ids = successful["run_id"].tolist()
if run_ids:
    selected_run_id = st.selectbox("Select a run", options=run_ids)
    if st.button("Show parameters"):
        run = client.get_run(selected_run_id)
        st.write("**Parameters**")
        st.json(run.data.params)
        st.write("**Metrics**")
        st.json(run.data.metrics)
