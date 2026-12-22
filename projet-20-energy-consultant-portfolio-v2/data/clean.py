import numpy as np
import pandas as pd

GENERATION_COLUMNS = ["nucleaire", "eolien", "solaire", "hydraulique", "bioenergies"]
ENR_COLUMNS = ["eolien", "solaire", "hydraulique", "bioenergies"]
WEATHER_COLUMNS = ["temperature", "precipitation"]

FILIERES = {
    "nuclear": "nucleaire",
    "wind_onshore": "eolien",
    "wind_offshore": "eolien",
    "solar": "solaire",
    "hydro_pumped_storage": "hydraulique",
    "hydro_run_of_river_and_poundage": "hydraulique",
    "hydro_water_reservoir": "hydraulique",
    "biomass": "bioenergies",
}

OUTPUT_COLUMNS = (
    ["date_heure", "consommation"] + GENERATION_COLUMNS + WEATHER_COLUMNS
    + ["heure", "mois", "jour_semaine", "est_weekend", "est_hiver",
       "heure_sin", "heure_cos", "mois_sin", "mois_cos",
       "conso_lag_48h", "conso_lag_7j", "conso_rolling_48h",
       "production_enr", "part_enr_pct", "taux_co2"]
)


def is_empty(df):
    return df is None or df.empty


def prepare_datetime(df, column):
    """Convertit une colonne en dates sans fuseau (heure de Paris)."""
    df = df.copy()
    try:
        dates = pd.to_datetime(df[column], errors="coerce")
    except ValueError:
        # Décalages horaires différents (+01:00 / +02:00) : passage par l'UTC.
        dates = pd.to_datetime(df[column], errors="coerce", utc=True)
    if dates.dt.tz is not None:
        dates = dates.dt.tz_convert("Europe/Paris").dt.tz_localize(None)
    df[column] = dates
    return df.dropna(subset=[column])


def prepare_consumption(df_conso):
    if is_empty(df_conso):
        raise ValueError("Le tableau de consommation est vide ou absent.")
    if "consommation" not in df_conso.columns:
        raise ValueError("La colonne consommation est absente.")
    df = prepare_datetime(df_conso, "date_heure")
    df["consommation"] = pd.to_numeric(df["consommation"], errors="coerce")
    df = df.set_index("date_heure")["consommation"].resample("1h").mean()
    return df.dropna().reset_index()


def prepare_generation(df_prod):
    if is_empty(df_prod):
        return pd.DataFrame(columns=["date_heure"] + GENERATION_COLUMNS)
    if not {"date_heure", "filiere", "production_mw"}.issubset(df_prod.columns):
        raise ValueError("Colonnes attendues : date_heure, filiere, production_mw.")

    df = prepare_datetime(df_prod, "date_heure")
    df["production_mw"] = pd.to_numeric(df["production_mw"], errors="coerce")
    df["filiere"] = df["filiere"].astype(str).str.lower().str.strip()

    # 1. Moyenne horaire de chaque filière RTE.
    df = df.groupby([pd.Grouper(key="date_heure", freq="1h"), "filiere"], as_index=False)["production_mw"].mean()
    # 2. Regroupement des filières RTE (ex. éolien terrestre + en mer) par addition.
    df["filiere"] = df["filiere"].map(FILIERES)
    df = df.dropna(subset=["filiere"])
    df = df.groupby(["date_heure", "filiere"], as_index=False)["production_mw"].sum(min_count=1)
    # 3. Format long -> large : une colonne par filière.
    df = df.pivot(index="date_heure", columns="filiere", values="production_mw").reset_index()
    df.columns.name = None
    return df.reindex(columns=["date_heure"] + GENERATION_COLUMNS)


def prepare_weather(df_meteo):
    if is_empty(df_meteo):
        return pd.DataFrame(columns=["date_heure"] + WEATHER_COLUMNS)
    if "time" not in df_meteo.columns:
        raise ValueError("La colonne time est absente du tableau météo.")

    df = df_meteo.copy()
    if "ville" in df.columns:
        df = df[df["ville"].astype(str).str.lower() == "paris"]
    df = prepare_datetime(df.rename(columns={"time": "date_heure"}), "date_heure")
    for column in WEATHER_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce") if column in df else np.nan
    df = df.set_index("date_heure")[WEATHER_COLUMNS].resample("1h").mean()
    return df.reset_index()


def clean_and_features(df_conso, df_prod=None, df_meteo=None):
    df = prepare_consumption(df_conso)
    df = df.merge(prepare_generation(df_prod), on="date_heure", how="left")
    df = df.merge(prepare_weather(df_meteo), on="date_heure", how="left")
    df = df.sort_values("date_heure").reset_index(drop=True)

    # Calendrier
    df["heure"] = df["date_heure"].dt.hour
    df["mois"] = df["date_heure"].dt.month
    df["jour_semaine"] = df["date_heure"].dt.dayofweek
    df["est_weekend"] = (df["jour_semaine"] >= 5).astype(int)
    df["est_hiver"] = df["mois"].isin([12, 1, 2]).astype(int)

    # Encodage cyclique
    for column, period in (("heure", 24), ("mois", 12)):
        df[f"{column}_sin"] = np.sin(2 * np.pi * df[column] / period)
        df[f"{column}_cos"] = np.cos(2 * np.pi * df[column] / period)

    # Historique (shift(1) avant rolling : l'heure en cours n'est pas incluse)
    df["conso_lag_48h"] = df["consommation"].shift(48)
    df["conso_lag_7j"] = df["consommation"].shift(168)
    df["conso_rolling_48h"] = df["consommation"].shift(1).rolling(48, min_periods=48).mean()

    # Énergie
    for column in GENERATION_COLUMNS + WEATHER_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df["production_enr"] = df[ENR_COLUMNS].sum(axis=1, min_count=1)
    df["part_enr_pct"] = df["production_enr"] / df["consommation"] * 100
    df["taux_co2"] = np.nan

    df = df.replace([np.inf, -np.inf], np.nan)
    return df[OUTPUT_COLUMNS]
