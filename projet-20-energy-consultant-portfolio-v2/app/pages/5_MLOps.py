import streamlit as st
import mlflow
import pandas as pd
import plotly.express as px

from pathlib import Path
from mlflow.tracking import MlflowClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MLFLOW_DB = PROJECT_ROOT / "mlflow.db"
TRACKING_URI = f"sqlite:///{MLFLOW_DB.as_posix()}"
EXPERIMENT_NAME = "td20-energy"
MODEL_NAME = "td20-energy-xgb"
st.title("🔬 MLOps — Monitoring des modèles")
st.caption("Suivi des expériences, comparaison des performances et gestion des versions")

@st.cache_resource
def get_mlflow_client():

    mlflow.set_tracking_uri(
        TRACKING_URI
    )

    return MlflowClient(
        tracking_uri=TRACKING_URI
    )


if not MLFLOW_DB.exists():

    st.warning(
        "Le dossier MLflow est introuvable. "
        "Lance d'abord un entraînement."
    )

    st.stop()


try:

    client = get_mlflow_client()

    experiment = client.get_experiment_by_name(
        EXPERIMENT_NAME
    )

except Exception as error:

    st.error(
        f"Erreur de connexion à MLflow : {error}"
    )

    st.stop()


if experiment is None:

    st.warning(
        "Aucune expérience enregistrée pour le moment."
    )

    st.stop()

@st.cache_data(ttl=60)
def load_runs(experiment_id):

    runs = mlflow.search_runs(
        experiment_ids=[experiment_id],
        order_by=["start_time DESC"]
    )

    return runs


runs = load_runs(
    experiment.experiment_id
)


if runs.empty:

    st.warning(
        "Aucun run disponible dans cette expérience."
    )

    st.stop()

st.subheader("Vue générale")

total_runs = len(runs)

successful_runs = (
    runs["status"] == "FINISHED"
).sum()

failed_runs = (
    runs["status"] == "FAILED"
).sum()

col1, col2, col3 = st.columns(3)

col1.metric(
    "Nombre de runs",
    total_runs
)

col2.metric(
    "Runs réussis",
    int(successful_runs)
)

col3.metric(
    "Runs échoués",
    int(failed_runs)
)


st.divider()

st.subheader("Historique des entraînements")

display_columns = [
    column
    for column in [
        "run_id",
        "status",
        "start_time",
        "metrics.rmse",
        "metrics.mae",
        "metrics.r2",
        "metrics.mape"
    ]
    if column in runs.columns
]

st.dataframe(
    runs[display_columns],
    width="stretch"
)


st.divider()

st.subheader("Comparaison des performances")

metric_columns = [
    column
    for column in [
        "metrics.rmse",
        "metrics.mae",
        "metrics.r2",
        "metrics.mape"
    ]
    if column in runs.columns
]

successful = runs[
    runs["status"] == "FINISHED"
].copy()

if not successful.empty and metric_columns:

    selected_metric = st.selectbox(
        "Métrique à comparer",
        options=metric_columns,
        format_func=lambda value: value.replace(
            "metrics.", ""
        ).upper()
    )

    comparison = successful[
        ["run_id", selected_metric]
    ].dropna()

    comparison = comparison.rename(
        columns={
            selected_metric: "Valeur"
        }
    )

    comparison["run_id"] = (
        comparison["run_id"].str[:8]
    )

    fig = px.bar(
        comparison,
        x="run_id",
        y="Valeur",
        title=f"Comparaison des runs — {selected_metric}",
        labels={
            "run_id": "Run",
            "Valeur": selected_metric
        }
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

else:

    st.info(
        "Aucune métrique disponible pour la comparaison."
    )


st.divider()

st.subheader("Registre des modèles")

try:

    versions = client.search_model_versions(
        filter_string=f"name='{MODEL_NAME}'"
    )

    if versions:

        versions_data = []

        for version in versions:

            versions_data.append({

                "Modèle": version.name,

                "Version": version.version,

                "Statut": version.status,

                "Run ID": version.run_id,

                "Création": version.creation_timestamp

            })

        versions_df = pd.DataFrame(
            versions_data
        )

        st.dataframe(
            versions_df,
            width="stretch"
        )

    else:

        st.info(
            "Aucune version enregistrée."
        )

except Exception as error:

    st.info(
        f"Registre indisponible : {error}"
    )

st.divider()

st.subheader("🏆 Modèle champion")

try:

    champion = client.get_model_version_by_alias(
        name=MODEL_NAME,
        alias="champion"
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Version champion",
        champion.version
    )

    col2.metric(
        "Statut",
        champion.status
    )

    st.write(
        "Run associé :",
        champion.run_id
    )

except Exception:

    st.info(
        "Aucun modèle n'a encore été désigné comme champion. "
        "Tu pourras lui attribuer cet alias après validation."
    )


st.divider()

st.subheader("Détail d'un entraînement")

run_ids = successful["run_id"].tolist()

if run_ids:

    selected_run_id = st.selectbox(
        "Sélectionner un run",
        options=run_ids
    )

    if st.button("Afficher les paramètres"):

        run = client.get_run(
            selected_run_id
        )

        st.write("**Paramètres**")

        st.json(
            run.data.params
        )

        st.write("**Métriques**")

        st.json(
            run.data.metrics
        )