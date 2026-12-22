import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))  # permet "python data/pipeline.py"

from data.fetch_rte_oauth import RTEDataFetcher
from data.fetch_entsoe import COUNTRY_CODES, get_load
from data.fetch_meteo import fetch_meteo_france
from data.clean import clean_and_features

DATABASE_PATH = PROJECT_ROOT / "database" / "energy.db"
SQL_DIR = PROJECT_ROOT / "sql"


def run_sql_script(path, connection):
    connection.executescript(path.read_text(encoding="utf-8"))
    connection.commit()


def remove_timezone(df):
    """SQLite stocke du texte : les dates sont enregistrées en heure de Paris, sans fuseau."""
    df = df.copy()
    for column in df.columns:
        if isinstance(df[column].dtype, pd.DatetimeTZDtype):
            df[column] = df[column].dt.tz_convert("Europe/Paris").dt.tz_localize(None)
    return df


def save_dataframe(df, table_name, date_column, start_date, end_date, connection):
    if df is None or df.empty:
        print(f" Aucune donnée à enregistrer dans {table_name}.")
        return
    if date_column not in df.columns:
        raise ValueError(f"La colonne {date_column} est absente du DataFrame {table_name}.")

    cursor = connection.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    )
    if cursor.fetchone():
        cursor.execute(
            f'DELETE FROM "{table_name}" WHERE "{date_column}" BETWEEN ? AND ?',
            (f"{start_date} 00:00:00", f"{end_date} 23:59:59"),
        )

    remove_timezone(df).to_sql(table_name, connection, if_exists="append", index=False)
    connection.commit()
    print(f" {len(df)} lignes enregistrées dans {table_name}.")


def run_full_pipeline(days_back=30):
    """Récupère, nettoie et enregistre les données énergétiques."""
    if days_back <= 0:
        raise ValueError("days_back doit être strictement positif.")

    end = date.today() - timedelta(days=5)
    start = end - timedelta(days=days_back - 1)
    start_date, end_date = start.isoformat(), end.isoformat()
    print(f"Début : {start_date}\nFin   : {end_date}")
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)

    try:
        run_sql_script(SQL_DIR / "setup.sql", conn)

        print("\nÉTAPE 1 — RÉCUPÉRATION RTE")
        fetcher = RTEDataFetcher()
        df_conso = fetcher.get_consumption(start_date, end_date)
        if df_conso.empty:
            raise ValueError("La récupération RTE n'a retourné aucune donnée de consommation.")
        df_prod = fetcher.get_generation(start_date, end_date)
        df_echanges = fetcher.get_exchanges(start_date, end_date)
        print(
            f"Consommation : {len(df_conso)} lignes\n"
            f"Production   : {len(df_prod)} lignes\n"
            f"Échanges     : {len(df_echanges)} lignes"
        )

        print("\nÉTAPE 2 — RÉCUPÉRATION ENTSO-E")
        dfs_europe = []
        for country, code in COUNTRY_CODES.items():
            print(f" Récupération : {country}")
            try:
                df_country = get_load(code, start.strftime("%Y%m%d"), end.strftime("%Y%m%d"))
                if df_country.empty:
                    print(f" Aucune donnée pour {country}")
                    continue
                df_country["pays"] = country
                dfs_europe.append(df_country)
                print(f" {len(df_country)} observations")
            except Exception as error:
                # Une erreur sur un pays ne bloque pas la récupération des autres.
                print(f" Erreur pour {country} : {error}")

        df_europe = (
            pd.concat(dfs_europe, ignore_index=True)
            if dfs_europe
            else pd.DataFrame(columns=["date_heure", "load_mw", "pays"])
        )

        print("\nÉTAPE 3 — RÉCUPÉRATION MÉTÉO")
        try:
            df_meteo = fetch_meteo_france(days_back=days_back)
            print(f" {len(df_meteo)} observations météo")
        except Exception as error:
            print(f" Récupération météo impossible : {error}")
            df_meteo = pd.DataFrame(columns=["time", "ville", "temperature", "precipitation"])

        print("\nÉTAPE 4 — NETTOYAGE ET FEATURES")
        df_clean = clean_and_features(df_conso, df_prod, df_meteo)
        print(f" {len(df_clean)} lignes après nettoyage")
        print(f" {len(df_clean.columns)} variables disponibles")

        print("\nÉTAPE 5 — STOCKAGE SQLITE")
        tables = (
            (df_clean, "eco2mix", "date_heure"),
            (df_echanges, "echanges", "date_heure"),
            (df_europe, "entsoe_load", "date_heure"),
            (df_meteo, "meteo", "time"),
        )
        for df, table, column in tables:
            save_dataframe(df, table, column, start_date, end_date, conn)
        run_sql_script(SQL_DIR / "views.sql", conn)

        print("=" * 55)
        print(f"Base SQLite : {DATABASE_PATH}")
        print(f"Consommation : {len(df_clean)} lignes")
        print(f"Échanges     : {len(df_echanges)} lignes")
        print(f"Europe       : {len(df_europe)} lignes")
        print(f"Météo        : {len(df_meteo)} lignes")
        print("=" * 55)

        return {
            "eco2mix": df_clean,
            "echanges": df_echanges,
            "entsoe_load": df_europe,
            "meteo": df_meteo,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    run_full_pipeline(days_back=30)
