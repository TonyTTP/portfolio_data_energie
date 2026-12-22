import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import mlflow
from mlflow.tracking import MlflowClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"
ML_TRACKING_SQL = PROJECT_ROOT / "sql" / "ml_tracking.sql"
MLFLOW_DB = PROJECT_ROOT / "mlflow.db"
TRACKING_URI = f"sqlite:///{MLFLOW_DB.as_posix()}"
ARTIFACT_URI = (PROJECT_ROOT / "mlruns").resolve().as_uri()
EXPERIMENT_NAME = "td20-energy"
MODEL_NAME = "td20-energy-xgb"
METRIC_COLUMNS = ["metrics.rmse", "metrics.mae", "metrics.r2", "metrics.mape"]


def configure_mlflow():
    mlflow.set_tracking_uri(TRACKING_URI)
    return MlflowClient(tracking_uri=TRACKING_URI)


def get_or_create_experiment(experiment_name=EXPERIMENT_NAME):
    client = configure_mlflow()
    experiment = client.get_experiment_by_name(experiment_name)
    if experiment is None:
        experiment_id = client.create_experiment(experiment_name, artifact_location=ARTIFACT_URI)
        print(f"Nouvelle expérience créée : {experiment_name}")
    else:
        experiment_id = experiment.experiment_id
        print(f"Expérience existante : {experiment_name}")
    return experiment_id


def get_experiment_runs(experiment_name=EXPERIMENT_NAME):
    configure_mlflow()
    experiment_id = get_or_create_experiment(experiment_name)
    runs = mlflow.search_runs(experiment_ids=[experiment_id], order_by=["start_time DESC"])
    if runs.empty:
        print("Aucun entraînement enregistré.")
        return runs
    columns_to_display = ["run_id", "status", "start_time", "end_time"] + METRIC_COLUMNS
    return runs[[column for column in columns_to_display if column in runs.columns]]


def compare_experiments(experiment_name=EXPERIMENT_NAME):
    runs = get_experiment_runs(experiment_name)
    if runs.empty:
        return runs
    if not any(column in runs.columns for column in METRIC_COLUMNS):
        print("Aucune métrique disponible.")
        return runs
    print("\nComparaison des entraînements :")
    print(runs.to_string(index=False))
    return runs


def timestamp_to_datetime(timestamp):
    if timestamp is None:
        return None
    return datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc).isoformat()


def sync_runs_to_sql(experiment_name=EXPERIMENT_NAME):
    client = configure_mlflow()
    experiment_id = get_or_create_experiment(experiment_name)
    experiment = client.get_experiment(experiment_id)
    runs = client.search_runs(experiment_ids=[experiment_id], max_results=1000,
                              order_by=["start_time DESC"])

    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.executescript(ML_TRACKING_SQL.read_text(encoding="utf-8"))
        cursor = connection.cursor()
        cursor.execute(
            """INSERT INTO ml_experiments (experiment_name, description) VALUES (?, ?)
               ON CONFLICT(experiment_name) DO UPDATE SET description = excluded.description""",
            (experiment.name, experiment.lifecycle_stage))
        cursor.execute("SELECT experiment_id FROM ml_experiments WHERE experiment_name = ?",
                       (experiment.name,))
        sql_experiment_id = cursor.fetchone()[0]

        for run in runs:
            run_id = run.info.run_id
            run_name = run.data.tags.get("mlflow.runName", "Unnamed run")
            cursor.execute(
                """INSERT INTO ml_runs (run_id, experiment_id, run_name, model_name, status,
                                        start_time, end_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(run_id) DO UPDATE SET run_name = excluded.run_name,
                       status = excluded.status, end_time = excluded.end_time""",
                (run_id, sql_experiment_id, run_name, MODEL_NAME, run.info.status,
                 timestamp_to_datetime(run.info.start_time),
                 timestamp_to_datetime(run.info.end_time)))

            for param_name, param_value in run.data.params.items():
                cursor.execute(
                    """INSERT INTO ml_params (run_id, param_name, param_value) VALUES (?, ?, ?)
                       ON CONFLICT(run_id, param_name) DO UPDATE SET param_value = excluded.param_value""",
                    (run_id, param_name, str(param_value)))

            # Les métriques du run sont remplacées : relancer la synchro ne crée pas de doublons.
            cursor.execute("DELETE FROM ml_metrics WHERE run_id = ?", (run_id,))
            for metric_name, metric_value in run.data.metrics.items():
                cursor.execute(
                    "INSERT INTO ml_metrics (run_id, metric_name, metric_value) VALUES (?, ?, ?)",
                    (run_id, metric_name, float(metric_value)))
        connection.commit()
    print(f"{len(runs)} runs synchronisés dans SQLite.")


if __name__ == "__main__":
    get_or_create_experiment()
    compare_experiments()
    sync_runs_to_sql()
