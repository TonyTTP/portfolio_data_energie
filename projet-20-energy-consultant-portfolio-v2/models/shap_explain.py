import json 
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import pandas as pd 
import shap 
import joblib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = PROJECT_ROOT / "models" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "xgboost_model.joblib"
X_TEST_PATH = ARTIFACTS_DIR / "x_test.csv"
FEATURES_PATH = ARTIFACTS_DIR / "features.json"
SHAP_DIR = ARTIFACTS_DIR / "shap"
SHAP_DIR.mkdir(parents=True, exist_ok=True)

def load_model_and_data(): 
    model = joblib.load(MODEL_PATH)
    X_test = pd.read_csv(X_TEST_PATH)
    with open(FEATURES_PATH, encoding="utf-8") as file:
        features = json.load(file)
    return (model,X_test[features])

def calculate_shap_values(model,X_test):
    explainer = shap.TreeExplainer(model)
    X_sample = X_test.head(2000)
    return X_sample,explainer(X_sample)

def save_feature_importance(X_sample, shap_values):
    importance = pd.DataFrame({
        "feature": X_sample.columns,
        "mean_abs_shap": abs(shap_values.values).mean(axis=0),
    }).sort_values("mean_abs_shap", ascending=False)
    output_path = SHAP_DIR / "shap_importance.csv"
    importance.to_csv(output_path, index=False)
    return importance

def create_summary_plot(shap_values):
    plt.figure()
    shap.plots.beeswarm(shap_values, max_display=10, show=False)
    plt.tight_layout()
    output_path = SHAP_DIR / "shap_summary.png"
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()

def create_bar_plot(shap_values):
    plt.figure()
    shap.plots.bar(shap_values, max_display=10, show=False)
    plt.tight_layout()
    output_path = SHAP_DIR / "shap_bar.png"
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()

def explain_one_prediction(X_sample, shap_values, index=0):
    if index < 0 or index >= len(X_sample):
        raise IndexError("Index de prédiction invalide.")
    plt.figure()
    shap.plots.waterfall(shap_values[index], max_display=10, show=False)
    plt.tight_layout()
    output_path = SHAP_DIR / f"shap_prediction_{index}.png"
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()

def explain_model():
    model, X_test = load_model_and_data()
    X_sample, shap_values = calculate_shap_values(model, X_test)
    save_feature_importance(X_sample, shap_values)
    create_summary_plot(shap_values)
    create_bar_plot(shap_values)
    explain_one_prediction(X_sample, shap_values, index=0)

if __name__ == "__main__":
    explain_model()
    





