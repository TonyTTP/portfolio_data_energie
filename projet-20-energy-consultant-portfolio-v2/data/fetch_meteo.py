import requests
from datetime import date, timedelta
import pandas as pd

BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

CITIES = {
    "Paris": (48.85, 2.35),
    "Lyon": (45.76, 4.83),
    "Marseille": (43.30, 5.36),
}


def fetch_city_weather(city_name, latitude, longitude, start_date, end_date):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
        "timezone": "Europe/Paris",
        "hourly": "temperature_2m,precipitation",
    }

    try:
        response = requests.get(BASE_URL, params=params, timeout=60)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.RequestException as error:
        raise RuntimeError(f"Erreur Open-Meteo pour {city_name} : {error}") from error

    hourly = data.get("hourly", {})
    if not {"time", "temperature_2m", "precipitation"}.issubset(hourly):
        raise ValueError(f"Aucune donnée météo disponible pour {city_name}")

    df = pd.DataFrame({
        "time": pd.to_datetime(hourly["time"], errors="coerce"),
        "ville": city_name,
        "temperature": pd.to_numeric(hourly["temperature_2m"], errors="coerce"),
        "precipitation": pd.to_numeric(hourly["precipitation"], errors="coerce"),
    })
    return df.dropna(subset=["time"]).reset_index(drop=True)


def fetch_meteo_france(days_back=30):
    if days_back <= 0:
        raise ValueError("days_back doit être strictement positif.")

    end = date.today() - timedelta(days=5)
    start = end - timedelta(days=days_back - 1)
    dataframes = []

    for city_name, (latitude, longitude) in CITIES.items():
        print(f"Récupération des données pour {city_name}")
        dataframes.append(fetch_city_weather(city_name, latitude, longitude,
                                             start.isoformat(), end.isoformat()))

    df_meteo = pd.concat(dataframes, ignore_index=True)
    df_meteo = df_meteo.drop_duplicates(subset=["time", "ville"])
    return df_meteo.sort_values(["ville", "time"]).reset_index(drop=True)


if __name__ == "__main__":
    df = fetch_meteo_france(7)
    print(df.head())
    print(f"{len(df)} lignes (attendu : 504)")
