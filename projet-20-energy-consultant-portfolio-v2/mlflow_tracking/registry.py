import mlflow
import mlflow.xgboost
from pathlib import Path
from mlflow.tracking import MlflowClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MLFLOW_DB = PROJECT_ROOT / "mlflow.db"
TRACKING_URI = f"sqlite:///{MLFLOW_DB.as_posix()}"
MODEL_NAME = "td20-energy-xgb"

def get_client():

    mlflow.set_tracking_uri(TRACKING_URI)

    return MlflowClient(tracking_uri=TRACKING_URI)

def register_model(run_id,artifact_path="model",model_name=MODEL_NAME):

    get_client()
    model_uri = (f"runs:/{run_id}/{artifact_path}")

    model_version = mlflow.register_model(model_uri=model_uri,name=model_name)

    return model_version

def list_model_versions(model_name=MODEL_NAME):

    client = get_client()

    versions = client.search_model_versions(
        filter_string=f"name='{model_name}'"
    )

    versions = sorted(versions,key=lambda version: int(version.version))


    for version in versions:

        print(
            f"Version {version.version} | "
            f"Statut : {version.status} | "
            f"Run : {version.run_id}"
        )
    return versions

def set_model_alias(
    version,
    alias,
    model_name=MODEL_NAME
):

    client = get_client()

    version = str(version)

    client.set_registered_model_alias(
        name=model_name,

        alias=alias,

        version=version
    )


def get_model_by_alias(alias="champion",model_name=MODEL_NAME):

    get_client()

    model_uri = (
        f"models:/{model_name}@{alias}"
    )

    model = mlflow.xgboost.load_model(
        model_uri
    )

    return model

def promote_candidate(version,model_name=MODEL_NAME):
    client = get_client()
    version = str(version)

    versions = client.search_model_versions(
        filter_string=f"name='{model_name}'"
    )

    existing_versions = [
        str(item.version)
        for item in versions
    ]

    if version not in existing_versions:

        raise ValueError(
            f"La version {version} n'existe pas "
            f"dans le registre {model_name}."
        )

    client.set_registered_model_alias(name=model_name,alias="champion",version=version)

def get_champion_info(model_name=MODEL_NAME):

    client = get_client()

    try:
        version = client.get_model_version_by_alias(
            name=model_name,
            alias="champion"
        )

    except Exception:

        print("Aucun modèle champion n'est encore défini.")
        return None

    information = {
        "name": version.name,
        "version": version.version,
        "run_id": version.run_id,
        "status": version.status
    }

    for key, value in information.items():
        print(f"{key} : {value}")
    return information

if __name__ == "__main__":
    list_model_versions()
    get_champion_info()