import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN_URL = "https://digital.iservices.rte-france.com/token/oauth/"


class RTEAuthManager:
    def __init__(self):
        self.client_id = os.getenv("RTE_CLIENT_ID")
        self.client_secret = os.getenv("RTE_CLIENT_SECRET")
        self.token_url = os.getenv("RTE_TOKEN_URL", TOKEN_URL)
        if not self.client_id or not self.client_secret:
            raise ValueError("RTE_CLIENT_ID ou RTE_CLIENT_SECRET est introuvable dans le .env")
        self.access_token = None
        self.token_expiry = 0

    def get_token(self):
        if self.access_token is not None and time.time() < self.token_expiry - 60:
            return self.access_token
        print("Demande d'un nouveau token")
        try:
            response = requests.post(
                self.token_url,
                auth=(self.client_id, self.client_secret),
                data={"grant_type": "client_credentials"},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=30)
            response.raise_for_status()
            token_data = response.json()
            self.access_token = token_data["access_token"]
            expires_in = int(token_data.get("expires_in", 3600))
            self.token_expiry = time.time() + expires_in
            return self.access_token
        except requests.exceptions.RequestException as error:
            raise RuntimeError(f"Erreur lors de l'authentification RTE : {error}") from error
        except (KeyError, ValueError) as error:
            raise RuntimeError("Réponse OAuth2 RTE invalide : "
                               "le champ access_token est absent ou incorrect.") from error

    def get_headers(self):
        token = self.get_token()
        return {"Authorization": f"Bearer {token}",
                "Accept": "application/json"}


if __name__ == "__main__":
    auth = RTEAuthManager()
    token_1 = auth.get_token()
    token_2 = auth.get_token()
    print("Tokens identiques :", token_1 == token_2)
