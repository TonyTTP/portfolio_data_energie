import sqlite3
from pathlib import Path
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from prophet import Prophet


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_ROOT = PROJECT_ROOT / "database" / "energy.db"
ARTIFACTS_DIR = PROJECT_ROOT / "models" / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = ARTIFACTS_DIR / "prophet_model.joblib"
TEST_PREDICTIONS_PATH = ARTIFACTS_DIR / "prophet_test_predictions.csv"
FORECAST_PATH = ARTIFACTS_DIR / "prophet_future_forecast.csv"
PLOT_PATH = ARTIFACTS_DIR / "prophet_forecast.png"


def load_consumption():
    if not DATABASE_ROOT.exists():
        raise FileNotFoundError(f"le fichier {DATABASE_ROOT} n'existe pas")
    with sqlite3.connect(DATABASE_ROOT) as connexion:
        df = pd.read_sql_query("""
        SELECT date_heure, consommation
        FROM eco2mix
        WHERE consommation IS NOT NULL
        ORDER BY date_heure""", connexion)
    if df.empty:
        raise ValueError("le dataframe est vide")
    df["date_heure"] = pd.to_datetime(df["date_heure"], errors="coerce")
    df["consommation"] = pd.to_numeric(df["consommation"], errors="coerce")
    df = df.dropna(subset=["consommation", "date_heure"])
    df = df.rename(columns={"date_heure": "ds", "consommation": "y"})
    df = df.set_index("ds").resample("1h").mean().dropna().reset_index()
    if len(df) < 336:
        raise ValueError("il y a trop peu de valeurs")
    return df


def create_model():
    return Prophet(
        daily_seasonality=True,
        weekly_seasonality=True,
        yearly_seasonality="auto",
        seasonality_mode="additive",
        interval_width=0.95,
    )

def evaluate_holdout(df, test_hours=168):
    if test_hours <= 0 or test_hours >= len(df):
        raise ValueError("la valeur du test est incorrecte")
    split_index = len(df) - test_hours
    train_df, test_df = df.iloc[:split_index].copy(), df.iloc[split_index:].copy()
    model = create_model()
    model.fit(train_df)
    future_test = model.make_future_dataframe(periods=len(test_df), freq="h",
                                              include_history=False)
    forecast = model.predict(future_test)
    predictions = test_df[["ds", "y"]].merge(
        forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]], on="ds", how="inner",
    ).rename(columns={"y": "actual", "yhat": "prediction"})
    predictions.to_csv(TEST_PREDICTIONS_PATH, index=False)
    return predictions


def train_final_model(df):
    model = create_model()
    model.fit(df)
    joblib.dump(model, MODEL_PATH)
    return model


def create_future_forecast(model, periods=168):
    if periods <= 0:
        raise ValueError("la période est erronée")
    future = model.make_future_dataframe(periods=periods, freq="h", include_history=False)
    forecast = model.predict(future)[["ds", "yhat", "yhat_lower", "yhat_upper"]]
    forecast.to_csv(FORECAST_PATH, index=False)
    return forecast


def create_forecast_plot(df, forecast):
    plt.figure(figsize=(14, 6))
    plt.plot(df["ds"], df["y"], label="Consommation réelle")
    plt.plot(forecast["ds"], forecast["yhat"], label="Consommation prédite")
    plt.fill_between(forecast["ds"], forecast["yhat_lower"], forecast["yhat_upper"],
                     alpha=0.2, label="Intervalle de confiance 95 %")
    plt.title("Prévision de la consommation électrique")
    plt.xlabel("Date")
    plt.ylabel("Consommation (MW)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(PLOT_PATH, dpi=150)
    plt.close()


def run_prophet_forecast(test_hours=168, forecast_hours=168):
    df = load_consumption()
    predictions = evaluate_holdout(df, test_hours=test_hours)
    model = train_final_model(df)
    forecast = create_future_forecast(model, periods=forecast_hours)
    create_forecast_plot(df, forecast)
    return {"test_predictions": predictions, "future_forecast": forecast}


if __name__ == "__main__":
    run_prophet_forecast(test_hours=168, forecast_hours=168)
