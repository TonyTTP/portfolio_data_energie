PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS eco2mix (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_heure TEXT NOT NULL,
    consommation REAL,
    nucleaire REAL,
    eolien REAL,
    solaire REAL,
    hydraulique REAL,
    bioenergies REAL,
    temperature REAL,
    precipitation REAL,
    heure INTEGER,
    mois INTEGER,
    jour_semaine INTEGER,
    est_weekend INTEGER,
    est_hiver INTEGER,
    heure_sin REAL,
    heure_cos REAL,
    mois_sin REAL,
    mois_cos REAL,
    conso_lag_48h REAL,
    conso_lag_7j REAL,
    conso_rolling_48h REAL,
    production_enr REAL,
    part_enr_pct REAL,
    taux_co2 REAL
);

CREATE TABLE IF NOT EXISTS echanges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_heure TEXT NOT NULL,
    pays_depart TEXT,
    pays_arrivee TEXT,
    flux_mw REAL
);

CREATE TABLE IF NOT EXISTS entsoe_load (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_heure TEXT NOT NULL,
    load_mw REAL,
    pays TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meteo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    time TEXT NOT NULL,
    ville TEXT NOT NULL,
    temperature REAL,
    precipitation REAL
);

CREATE INDEX IF NOT EXISTS idx_eco2mix_date
ON eco2mix(date_heure);

CREATE INDEX IF NOT EXISTS idx_echanges_date
ON echanges(date_heure);

CREATE INDEX IF NOT EXISTS idx_entsoe_date
ON entsoe_load(date_heure);

CREATE INDEX IF NOT EXISTS idx_entsoe_pays
ON entsoe_load(pays);

CREATE INDEX IF NOT EXISTS idx_meteo_date_ville
ON meteo(time, ville);
