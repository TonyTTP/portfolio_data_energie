import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = PROJECT_ROOT / "models" / "artifacts"
XGB_PREDICTIONS_PATH = ARTIFACTS_DIR / "xgboost_predictions.csv"
PROPHET_PREDICTIONS_PATH = ARTIFACTS_DIR / "prophet_test_predictions.csv"
METRICS_PATH = ARTIFACTS_DIR / "model_comparison.csv"


def calculate_metrics(y_true, y_pred):
    y_true, y_pred = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    valid = np.isfinite(y_true) & np.isfinite(y_pred)
    y_true, y_pred = y_true[valid], y_pred[valid]
    if len(y_true) == 0:
        raise ValueError("Aucune prédiction valide à évaluer.")

    non_zero = np.abs(y_true) > 1e-8
    mape = (np.mean(np.abs((y_true[non_zero] - y_pred[non_zero]) / y_true[non_zero])) * 100
        if np.any(non_zero) else np.nan
    )
    return {
        "MAE": mean_absolute_error(y_true, y_pred),
        "RMSE": np.sqrt(mean_squared_error(y_true, y_pred)),
        "R2": r2_score(y_true, y_pred) if len(y_true) >= 2 else np.nan,
        "MAPE": mape,
        "observations": len(y_true),
    }


def evaluate_predictions(path, model_name):
    if not path.exists():
        print(f" Prédictions {model_name} introuvables.")
        return None

    df = pd.read_csv(path)
    if not {"actual", "prediction"}.issubset(df.columns):
        raise ValueError(f"Colonnes manquantes dans les prédictions {model_name}.")
    metrics = calculate_metrics(df["actual"], df["prediction"])
    metrics["model"] = model_name
    return metrics


def evaluate_xgboost():
    return evaluate_predictions(XGB_PREDICTIONS_PATH, "XGBoost")


def evaluate_prophet():
    return evaluate_predictions(PROPHET_PREDICTIONS_PATH, "Prophet")


def compare_models():
    results = [
        metrics for metrics in (evaluate_xgboost(), evaluate_prophet())
        if metrics is not None
    ]
    if not results:
        raise FileNotFoundError(
            "Aucune prédiction disponible. Lance d'abord les entraînements.")

    columns = ["model", "MAE", "RMSE", "R2", "MAPE", "observations"]
    df_results = pd.DataFrame(results)[columns].sort_values("RMSE")
    df_results.to_csv(METRICS_PATH, index=False)
    print(df_results.to_string(index=False))
    print(METRICS_PATH)
    return df_results


if __name__ == "__main__":
    compare_models()

