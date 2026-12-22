"""Affiche la structure brute des réponses de l'API RTE (consommation, production, échanges)."""

import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

# Le .env est cherché à la racine du projet (projet-20-.../.env)
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

TOKEN_URL = os.getenv("RTE_TOKEN_URL", "https://digital.iservices.rte-france.com/token/oauth/")
BASE = "https://digital.iservices.rte-france.com/open_api"
URLS = {
    "consommation": os.getenv("RTE_CONSUMPTION_URL", f"{BASE}/consumption/v1/short_term"),
    "production": os.getenv("RTE_GENERATION_URL",
        f"{BASE}/actual_generation/v1/actual_generations_per_production_type"),
    "echanges": os.getenv("RTE_EXCHANGES_URL", f"{BASE}/physical_flow/v1/physical_flows"),
}
PARAMS = {"start_date": "2026-11-01T00:00:00+01:00", "end_date": "2026-11-02T00:00:00+01:00"}


def get_token():
    client_id = os.getenv("RTE_CLIENT_ID")
    client_secret = os.getenv("RTE_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise SystemExit("RTE_CLIENT_ID / RTE_CLIENT_SECRET introuvables dans le .env")
    response = requests.post(TOKEN_URL, auth=(client_id, client_secret),
                             data={"grant_type": "client_credentials"}, timeout=30)
    response.raise_for_status()
    return response.json()["access_token"]


def show_structure(obj, indent=0):
    """Affiche l'arborescence du JSON : clés, types, taille des listes."""
    pad = "    " * indent
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(value, (dict, list)):
                size = f" ({len(value)} éléments)" if isinstance(value, list) else ""
                print(f"{pad}{key}: {type(value).__name__}{size}")
                show_structure(value, indent + 1)
            else:
                print(f"{pad}{key}: {value!r}")
    elif isinstance(obj, list) and obj:
        print(f"{pad}[0] (premier élément) :")
        show_structure(obj[0], indent + 1)


headers = {"Authorization": f"Bearer {get_token()}", "Accept": "application/json"}

for name, url in URLS.items():
    print(f"\n{'=' * 60}\n{name.upper()}  →  {url}\n{'=' * 60}")
    response = requests.get(url, headers=headers, params=PARAMS, timeout=60)
    print("Code HTTP :", response.status_code)
    if not response.ok:
        print(response.text[:500])
        continue
    payload = response.json()
    show_structure(payload)
    # Sauvegarde la réponse complète pour l'ouvrir dans VS Code si besoin
    out = Path(__file__).with_name(f"exemple_reponse_{name}.json")
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Réponse complète enregistrée dans {out.name}")
