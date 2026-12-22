import os
import xml.etree.ElementTree as ET
from datetime import timedelta

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

COUNTRY_CODES = {
    "France": "10YFR-RTE------C",
    "Allemagne": "10Y1001A1001A83F",
    "Espagne": "10YES-REE------0",
}

BASE_URL = "https://web-api.tp.entsoe.eu/api"

RESOLUTIONS = {
    "PT15M": timedelta(minutes=15),
    "PT30M": timedelta(minutes=30),
    "PT60M": timedelta(minutes=60),
}


def _to_entsoe_date(day):
    """Minuit heure de Paris converti en UTC, au format AAAAMMJJHHMM attendu par ENTSO-E."""
    return day.tz_localize("Europe/Paris").tz_convert("UTC").strftime("%Y%m%d%H%M")


def get_load(country_code, start_date, end_date):
    """Consommation réalisée d'un pays. Dates "AAAAMMJJ", fin incluse."""
    api_key = os.getenv("ENTSOE_API_KEY")
    if not api_key:
        raise ValueError("ENTSOE_API_KEY est introuvable dans le .env")

    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date) + pd.Timedelta(days=1)
    params = {
        "securityToken": api_key,
        "documentType": "A65",
        "processType": "A16",
        "outBiddingZone_Domain": country_code,
        "periodStart": _to_entsoe_date(start),
        "periodEnd": _to_entsoe_date(end),
    }
    response = requests.get(BASE_URL, params=params, timeout=60)
    response.raise_for_status()
    root = ET.fromstring(response.content)
    namespace = {"ns": root.tag.split("}")[0].strip("{")}

    rows = []
    for period in root.findall(".//ns:Period", namespace):
        period_start = pd.to_datetime(period.find("ns:timeInterval/ns:start", namespace).text, utc=True)
        interval = RESOLUTIONS[period.find("ns:resolution", namespace).text]
        for point in period.findall("ns:Point", namespace):
            position = int(point.find("ns:position", namespace).text)
            rows.append({
                "date_heure": period_start + (position - 1) * interval,
                "load_mw": float(point.find("ns:quantity", namespace).text)})

    df = pd.DataFrame(rows, columns=["date_heure", "load_mw"])
    df["date_heure"] = pd.to_datetime(df["date_heure"], utc=True).dt.tz_convert("Europe/Paris")
    return df.drop_duplicates("date_heure").sort_values("date_heure").reset_index(drop=True)
