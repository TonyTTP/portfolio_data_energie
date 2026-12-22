# Consignes — Projet 20 : Energy Consultant Portfolio v2

Objectif global : construire un pipeline qui récupère des données électriques (RTE, ENTSO-E)
et météo (Open-Meteo), les nettoie, crée des variables pour le machine learning et les stocke
dans une base SQLite.

```
auth_rte.py ──► fetch_rte_oauth.py ──┐
fetch_entsoe.py ─────────────────────┼──► clean.py ──► pipeline.py ──► database/energy.db
fetch_meteo.py ──────────────────────┘
```

## Règles communes à tous les modules

- Tous les fichiers sont dans le dossier `data/`.
- **Noms de fichiers sans chiffre au début** (sinon ils ne peuvent pas être importés) :
  `auth_rte.py`, `fetch_rte_oauth.py`, `fetch_entsoe.py`, `fetch_meteo.py`, `clean.py`, `pipeline.py`.
- Aucun secret écrit dans le code : tout passe par le fichier `.env` (ignoré par Git).
- Toute requête HTTP a un `timeout`.
- Une erreur HTTP doit arrêter le module avec une erreur claire (jamais de résultat vide en silence).
- **Respecter les contrats d'entrée / sortie ci-dessous** : les modules s'emboîtent,
  un nom de colonne différent casse le module suivant.
- Méthode : plan en français → code par petits morceaux → `print` de vérification → commit.

---

## 1. `auth_rte.py` — Authentification RTE

**Objectif** : obtenir un jeton d'accès (token) pour l'API RTE et le réutiliser tant qu'il est valide.

**Source**
- Serveur de token : `https://digital.iservices.rte-france.com/token/oauth/`
- Protocole : OAuth2, flux « client credentials ».
- Identifiants dans le `.env` : `RTE_CLIENT_ID`, `RTE_CLIENT_SECRET`.
- Documentation : portail data.rte-france.com, rubrique authentification.

**À écrire**
- Une classe `RTEAuthManager` :
  - à la création : lit les identifiants et s'arrête avec une erreur claire s'il en manque un ;
  - `get_token()` : renvoie un token valide ;
  - `get_headers()` : renvoie les en-têtes à joindre à chaque appel d'API RTE
    (le token au format attendu par RTE + demande de réponse en JSON).

**Règles**
- Ne pas redemander de token à chaque appel : le garder en mémoire et le renouveler
  **un peu avant** son expiration (la durée de validité est donnée dans la réponse du serveur).
- Si la réponse du serveur ne contient pas de token, erreur claire.

**Vérification**
- Deux appels successifs à `get_token()` : un seul message « nouveau token » doit s'afficher,
  et les deux tokens sont identiques.
- Avec un faux identifiant dans le `.env` : erreur 401 transformée en message clair.

**Notions** : `.env`, classe / `__init__` / `self`, `requests.post`, authentification Basic,
OAuth2, header `Authorization`, `time.time()`, `try/except`.

---

## 2. `fetch_rte_oauth.py` — Données RTE

**Objectif** : récupérer la consommation, la production par filière et les échanges
aux frontières de la France, sous forme de tableaux pandas.

**Source**
- Base : `https://digital.iservices.rte-france.com/open_api`
- API à utiliser (abonnement nécessaire sur le portail RTE) :
  consommation `consumption/v1/short_term`,
  production `actual_generation/v1/actual_generations_per_production_type`,
  échanges `physical_flow/v1/physical_flows`.
- Authentification : `RTEAuthManager` du module 1.
- Réponse : JSON imbriqué (à explorer avant de coder : `exemple_reponse_*.json`).

**À écrire**
- Une classe `RTEDataFetcher` avec trois méthodes, qui prennent toutes
  `start_date` et `end_date` au format `"AAAA-MM-JJ"` (**fin incluse**) :

| Méthode | Colonnes renvoyées | Une ligne = |
|---|---|---|
| `get_consumption` | `date_heure`, `consommation` | un pas de 15 min |
| `get_generation` | `date_heure`, `filiere`, `production_mw` | une filière à une heure |
| `get_exchanges` | `date_heure`, `pays_depart`, `pays_arrivee`, `flux_mw` | un flux à un pas de temps |

**Règles**
- RTE attend des dates avec heure et fuseau : à toi de convertir `"AAAA-MM-JJ"` au bon format,
  et de gérer la fin incluse.
- Consommation : uniquement la consommation **réalisée** (la réponse contient aussi des prévisions).
- Production : exclure la série qui est la somme de toutes les filières ;
  `filiere` en minuscules (ex. `nuclear`, `wind_onshore`).
- `date_heure` : vraies dates, heure de Paris.
- Si un appel renvoie 401, renouveler le token et réessayer une fois.

**Vérification** (sur 1 jour)
- Consommation : 96 lignes, valeurs entre 30 000 et 90 000 MW, première ligne à 00:00.
- Production : 24 lignes par filière, aucune ligne pour la série « somme ».
- Échanges : chaque frontière apparaît dans les deux sens.

**Notions** : `requests.get` avec `headers` / `params`, JSON imbriqué, boucles imbriquées
→ liste de dictionnaires, `pd.DataFrame`, `pd.to_datetime` + fuseaux, filtre booléen, `rename`.

---

## 3. `fetch_entsoe.py` — Consommation européenne (ENTSO-E)

**Objectif** : récupérer la consommation réelle de plusieurs pays européens.

**Source**
- API : `https://web-api.tp.entsoe.eu/api`
- Documentation : « Transparency Platform RESTful API – user guide »
  (annexe « Complete parameter list » pour les codes).
- Clé API dans le `.env` : `ENTSOE_API_KEY` (passée en paramètre de la requête).
- Réponse : **XML avec namespace**.

**À écrire**
- Un dictionnaire `COUNTRY_CODES` : France, Allemagne, Espagne → leur code de zone (EIC).
- Une fonction `get_load(country_code, start_date, end_date)` :
  dates au format `"AAAAMMJJ"`, renvoie un DataFrame `date_heure` | `load_mw`.

**Règles**
- Données : consommation **totale** du pays, valeurs **réalisées** (trouver les codes dans la doc).
- L'heure de chaque valeur n'est pas fournie directement : la calculer à partir du début de
  la période, du pas de temps et de la position du point.
- Le pas de temps peut être de 15, 30 ou 60 min selon le pays : gérer les trois.
- `date_heure` en heure de Paris, trié, sans doublon, index renuméroté.

**Vérification**
- France sur 1 jour : 96 lignes (pas de 15 min) ou 24 (pas de 1 h), valeurs proches de celles
  de RTE pour la même journée, première ligne à 00:00.
- Allemagne : ordre de grandeur 40 000 à 80 000 MW.

**Notions** : paramètres d'URL, XML (`ElementTree`, `find`, `findall`, `.text`), namespace,
`timedelta`, calcul d'horodatage, `drop_duplicates`.

---

## 4. `fetch_meteo.py` — Météo historique (Open-Meteo)

**Objectif** : récupérer la température et les précipitations horaires de plusieurs villes françaises.

**Source**
- API Archive : `https://archive-api.open-meteo.com/v1/archive` (gratuite, sans clé).
- Documentation : open-meteo.com, page « Historical Weather API ».
- Réponse : JSON.

**À écrire**
- Un dictionnaire `CITIES` : Paris, Lyon, Marseille → latitude / longitude.
- `fetch_city_weather(city_name, latitude, longitude, start_date, end_date)` :
  une ville, dates `"AAAA-MM-JJ"`, renvoie `time` | `ville` | `temperature` | `precipitation`.
- `fetch_meteo_france(days_back=30)` : toutes les villes, sur les `days_back` derniers jours,
  dans un seul tableau.

**Règles**
- Demander les données horaires directement en heure de Paris (paramètre de l'API).
- Les données archive ont quelques jours de retard : la période doit **se terminer 5 jours
  avant aujourd'hui**.
- `days_back` doit être strictement positif, sinon erreur.
- Tableau final : sans doublon (même heure + même ville), trié par ville puis par heure.

**Vérification**
- `fetch_meteo_france(7)` : 3 villes × 7 jours × 24 h = 504 lignes.
- Températures plausibles pour la saison, précipitations ≥ 0.

**Notions** : JSON « en colonnes » (listes parallèles) → DataFrame, `date.today()`,
`timedelta`, `isoformat`, boucle sur un dictionnaire, `pd.concat`.

---

## 5. `clean.py` — Nettoyage et variables pour le ML

**Objectif** : assembler consommation, production et météo en **un seul tableau horaire**
prêt pour l'analyse et l'entraînement d'un modèle de prévision de consommation.

**Entrées** : les tableaux des modules 2 (consommation, production) et 4 (météo).

**À écrire**
- `prepare_datetime(df, column)` : convertit une colonne en dates **sans fuseau**
  (heure de Paris), supprime les dates invalides.
- `prepare_consumption(df_conso)` : consommation moyenne **par heure**.
- `prepare_generation(df_prod)` : production moyenne par heure avec **une colonne par filière** :
  `nucleaire`, `eolien`, `solaire`, `hydraulique`, `bioenergies`.
- `prepare_weather(df_meteo)` : météo de **Paris uniquement**, par heure, colonnes
  `date_heure`, `temperature`, `precipitation`.
- `clean_and_features(df_conso, df_prod=None, df_meteo=None)` : la fonction principale.

**Règles de regroupement des filières RTE**
- `nucleaire` ← nuclear ; `eolien` ← wind_onshore + wind_offshore ; `solaire` ← solar ;
  `hydraulique` ← toutes les filières hydro ; `bioenergies` ← biomass.
- Les autres filières (fossiles, déchets…) ne sont pas gardées.

**Variables à créer dans `clean_and_features`**
- Calendrier : `heure`, `mois`, `jour_semaine` (lundi = 0), `est_weekend` (0/1), `est_hiver` (0/1, déc-janv-fév).
- Encodage cyclique : `heure_sin`, `heure_cos`, `mois_sin`, `mois_cos`
  (23 h doit être « proche » de 0 h, décembre de janvier).
- Historique : `conso_lag_48h`, `conso_lag_7j` (consommation 48 h et 7 jours avant),
  `conso_rolling_48h` (moyenne des 48 h **précédentes**, sans inclure l'heure en cours).
- Énergie : `production_enr` (somme des 4 filières renouvelables), `part_enr_pct` (en % de la consommation).
- `taux_co2` : colonne vide (pas encore de source).

**Règles**
- La consommation est la base : production et météo s'y rattachent par `date_heure`
  (une heure sans météo garde sa ligne, avec des valeurs vides).
- Une donnée manquante **n'est pas** remplacée par 0.
- Aucune valeur infinie dans le résultat (division par zéro).
- Si la production ou la météo est absente (`None` ou vide), le tableau est quand même produit.

**Vérification**
- 1 jour de données → 24 lignes ; 30 jours → 720 lignes.
- `heure` de 0 à 23 ; `heure_sin`/`heure_cos` entre -1 et 1.
- Les 48 premières lignes ont `conso_lag_48h` vide.
- `part_enr_pct` entre 0 et 100 la plupart du temps.

**Notions** : `resample`, `groupby` + `pd.Grouper`, `pivot` (format long → large), `map`,
`merge` (left), `.dt.hour` etc., `np.sin`/`np.cos`, `shift`, `rolling`, `sum(min_count=1)`,
fuite de données (data leakage).

---

## 6. `pipeline.py` — Pipeline complet + stockage SQLite

**Objectif** : tout enchaîner en une commande et enregistrer les résultats dans une base SQLite.

**À écrire**
- `save_dataframe(df, table_name, date_column, start_date, end_date, connection)` :
  enregistre un tableau dans une table SQLite.
- `run_full_pipeline(days_back=30)` : récupération → nettoyage → stockage, avec un bilan affiché.
- Le fichier se lance directement : `python data/pipeline.py`.

**Base de données**
- Fichier : `database/energy.db` à la racine du projet (dossier créé s'il n'existe pas).
- Tables : `eco2mix` (tableau de `clean.py`), `echanges`, `entsoe_load`
  (France + Allemagne + Espagne avec une colonne `pays`), `meteo`.

**Règles**
- Même période pour toutes les sources : les `days_back` derniers jours, **se terminant
  5 jours avant aujourd'hui**.
- **Relancer le pipeline ne doit pas créer de doublons** : avant d'insérer, supprimer les
  lignes existantes de la même période (si la table existe déjà).
- Requêtes SQL **paramétrées** (pas de valeurs collées dans le texte SQL).
- Si un pays ENTSO-E ou la météo échoue : afficher l'erreur et **continuer** avec le reste.
- Si la consommation RTE est vide : arrêter le pipeline (sans elle, rien n'a de sens).
- La connexion à la base est **toujours fermée**, même en cas d'erreur.
- La fonction renvoie un dictionnaire `{nom_table: DataFrame}`.

**Vérification**
- Lancer deux fois de suite : le nombre de lignes de chaque table est **identique** après
  chaque lancement.
- Ouvrir `energy.db` (extension VS Code SQLite ou `pd.read_sql`) :
  `SELECT COUNT(*) FROM eco2mix` ≈ 24 × `days_back`.
- Couper Internet pendant l'étape météo : le pipeline continue et le signale.

**Notions** : imports entre modules, `pathlib.Path`, `sqlite3` (connexion, curseur,
`execute` avec `?`, `commit`), `df.to_sql`, `try/finally`, gestion d'erreurs par étape,
`if __name__ == "__main__":`.
