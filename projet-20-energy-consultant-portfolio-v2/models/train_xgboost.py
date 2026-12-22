import json
import sqlite3
from pathlib import Path

import joblib
import mlflow
import mlflow.xgboost
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"
ARTIFACTS_DIR = PROJECT_ROOT / "models" / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = ARTIFACTS_DIR / "xgboost_model.joblib"
X_TEST_PATH = ARTIFACTS_DIR / "x_test.csv"
Y_TEST_PATH = ARTIFACTS_DIR / "y_test.csv"
PREDICTIONS_PATH = ARTIFACTS_DIR / "xgboost_predictions.csv"
METRICS_PATH = ARTIFACTS_DIR / "xgboost_metrics.json"
FEATURES_PATH = ARTIFACTS_DIR / "features.json"
MLFLOW_DB = PROJECT_ROOT / "mlflow.db"
TRACKING_URI = f"sqlite:///{MLFLOW_DB.as_posix()}"
ARTIFACT_URI = (PROJECT_ROOT / "mlruns").resolve().as_uri()

FEATURES = [
    "heure_sin", "heure_cos", "mois_sin", "mois_cos", "est_weekend",
    "est_hiver", "conso_lag_48h", "conso_lag_7j",
    "conso_rolling_48h", "temperature",
]
TARGET = "conso_mw"


def load_data():
    if not DATABASE_PATH.exists():
        raise FileNotFoundError(f"Base SQLite introuvable : {DATABASE_PATH}")

    with sqlite3.connect(DATABASE_PATH) as connection:
        df = pd.read_sql_query("SELECT * FROM v_ml_ready ORDER BY date_heure", connection)
    if df.empty:
        raise ValueError("La vue v_ml_ready ne contient aucune donnée.")

    df["date_heure"] = pd.to_datetime(df["date_heure"], errors="coerce")
    df = df.dropna(subset=["date_heure", TARGET] + FEATURES)
    df = df.sort_values("date_heure").reset_index(drop=True)
    if len(df) < 100:
        raise ValueError("Pas assez de données pour entraîner le modèle.")
    print(f"Nombre de lignes disponibles : {len(df)}")
    return df


def calculate_metrics(y_true, y_pred):
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2 = r2_score(y_true, y_pred)
    non_zero = np.abs(y_true) > 1e-8
    mape = (np.mean(np.abs((y_true[non_zero] - y_pred[non_zero]) / y_true[non_zero])) * 100)
    return {"MAE": float(mae), "RMSE": float(rmse), "R2": float(r2), "MAPE": float(mape)}

def train_and_track(experiment_name="td20-energy", test_size=0.2):
    if not 0 < test_size < 1:
        raise ValueError("test_size doit être compris entre 0 et 1.")
    df = load_data()
    X, y, dates = df[FEATURES], df[TARGET], df["date_heure"]
    split_index = int(len(df) * (1 - test_size))
    if split_index == 0 or split_index >= len(df):
        raise ValueError("La séparation train/test est impossible.")

    X_train, X_test = X.iloc[:split_index], X.iloc[split_index:]
    y_train, y_test = y.iloc[:split_index], y.iloc[split_index:]
    dates_test = dates.iloc[split_index:]
    print(f"Données d'entraînement : {len(X_train)}")
    print(f"Données de test : {len(X_test)}")

    params = {
        "n_estimators": 500, "learning_rate": 0.05, "max_depth": 6,
        "subsample": 0.8, "colsample_bytree": 0.8,
        "objective": "reg:squarederror", "random_state": 42, "n_jobs": -1,}
    mlflow.set_tracking_uri(TRACKING_URI)
    if mlflow.get_experiment_by_name(experiment_name) is None:
        mlflow.create_experiment(experiment_name, artifact_location=ARTIFACT_URI)
    mlflow.set_experiment(experiment_name)

    with mlflow.start_run(run_name="xgb_td20_v1"):
        model = xgb.XGBRegressor(**params)
        model.fit(X_train, y_train, verbose=False)
        y_pred = model.predict(X_test)
        metrics = calculate_metrics(y_test.to_numpy(), y_pred)

        for name, value in metrics.items():
            print(f"{name} : {value:.4f}")

        joblib.dump(model, MODEL_PATH)
        X_test.to_csv(X_TEST_PATH, index=False)
        y_test.to_csv(Y_TEST_PATH, index=False, header=[TARGET])
        pd.DataFrame({
            "date_heure": dates_test.to_numpy(),
            "actual": y_test.to_numpy(),
            "prediction": y_pred,}).to_csv(PREDICTIONS_PATH, index=False)

        with open(FEATURES_PATH, "w", encoding="utf-8") as file:
            json.dump(FEATURES, file, indent=4)
        with open(METRICS_PATH, "w", encoding="utf-8") as file:
            json.dump(metrics, file, indent=4)

        mlflow.log_params(params)
        mlflow.log_param("test_size", test_size)
        mlflow.log_param("features_count", len(FEATURES))
        mlflow.log_metrics({name.lower(): value for name, value in metrics.items()})
        mlflow.xgboost.log_model(model, artifact_path="model")
        for path in (MODEL_PATH, PREDICTIONS_PATH, FEATURES_PATH):
            mlflow.log_artifact(str(path))

    return model, metrics

if __name__ == "__main__":
    model, metrics = train_and_track()
    print("\nEntraînement terminé.")
