import os
import requests
import pandas as pd
from dotenv import load_dotenv
from data.auth_rte import RTEAuthManager

load_dotenv()

BASE_URL = "https://digital.iservices.rte-france.com/open_api"


class RTEDataFetcher:

    def __init__(self):
        self.auth = RTEAuthManager()
        self.consumption_url = os.getenv("RTE_CONSUMPTION_URL",
            f"{BASE_URL}/consumption/v1/short_term")
        self.generation_url = os.getenv("RTE_GENERATION_URL",
            f"{BASE_URL}/actual_generation/v1/actual_generations_per_production_type")
        self.exchanges_url = os.getenv("RTE_EXCHANGES_URL",
            f"{BASE_URL}/physical_flow/v1/physical_flows")
        self.timeout = 60

    @staticmethod
    def _to_rte_dates(start_date, end_date):
        """Convertit "AAAA-MM-JJ" en dates RTE avec fuseau (fin incluse)."""
        start = pd.Timestamp(start_date).tz_localize("Europe/Paris")
        end = (pd.Timestamp(end_date) + pd.Timedelta(days=1)).tz_localize("Europe/Paris")
        return start.isoformat(), end.isoformat()

    def _request(self, url, start_date, end_date):
        rte_start, rte_end = self._to_rte_dates(start_date, end_date)
        params = {"start_date": rte_start, "end_date": rte_end}

        try:
            response = requests.get(url,
                headers=self.auth.get_headers(),
                params=params,
                timeout=self.timeout)

            if response.status_code == 401:
                self.auth.access_token = None
                response = requests.get(url,
                    headers=self.auth.get_headers(),
                    params=params,
                    timeout=self.timeout)

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as error:
            raise RuntimeError(f"Erreur API RTE : {error}") from error

        except ValueError as error:
            raise RuntimeError("La réponse RTE n'est pas un JSON valide.") from error

    @staticmethod
    def _flatten(series, infos):
        rows = []
        for serie in series:
            for mesure in serie.get("values", []):
                row = {info: serie.get(info) for info in infos}
                row["date_heure"] = mesure["start_date"]
                row["valeur"] = mesure["value"]
                rows.append(row)
        df = pd.DataFrame(rows, columns=infos + ["date_heure", "valeur"])
        df["date_heure"] = pd.to_datetime(df["date_heure"], utc=True).dt.tz_convert("Europe/Paris")
        return df

    def get_consumption(self, start_date, end_date):
        data = self._request(self.consumption_url, start_date, end_date)
        df = self._flatten(data.get("short_term", []), ["type"])
        df = df[df["type"] == "REALISED"]
        return (df[["date_heure", "valeur"]]
                .rename(columns={"valeur": "consommation"})
                .sort_values("date_heure").reset_index(drop=True))

    def get_generation(self, start_date, end_date):
        data = self._request(self.generation_url, start_date, end_date)
        df = self._flatten(data.get("actual_generations_per_production_type", []),
                           ["production_type"])
        df = df[df["production_type"] != "TOTAL"].copy()
        df["production_type"] = df["production_type"].str.lower()
        df = df.rename(columns={"production_type": "filiere", "valeur": "production_mw"})
        return df[["date_heure", "filiere", "production_mw"]].reset_index(drop=True)

    def get_exchanges(self, start_date, end_date):
        data = self._request(self.exchanges_url, start_date, end_date)
        df = self._flatten(data.get("physical_flows", []),
                           ["sender_country_name", "receiver_country_name"])
        df = df.rename(columns={
            "sender_country_name": "pays_depart",
            "receiver_country_name": "pays_arrivee",
            "valeur": "flux_mw"})
        return df[["date_heure", "pays_depart", "pays_arrivee", "flux_mw"]]
