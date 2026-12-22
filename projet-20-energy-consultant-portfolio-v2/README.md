# Energy Consultant Portfolio v2

An end-to-end data project about the French electricity system.
It collects real data from public energy APIs, cleans it, stores it in a SQLite database,
forecasts electricity consumption with machine learning, and presents everything
in an interactive Streamlit web app.

This is project 20 of my energy data portfolio. It brings together the skills from the
previous projects (APIs, SQL, forecasting, explainability, MLOps) in one complete platform.

## What the project does

- **Collects data** from three sources:
  - **RTE** (French grid operator): consumption, production by energy source, and cross-border flows, through an OAuth2-secured API.
  - **ENTSO-E**: electricity demand in France, Germany and Spain, from an XML API.
  - **Open-Meteo**: hourly temperature and rainfall in Paris, Lyon and Marseille.
- **Cleans and prepares** one hourly table with calendar features, cyclical encoding,
  past consumption (lags and rolling average) and the share of renewable energy.
- **Stores** everything in SQLite. Running the pipeline twice does not create duplicates.
- **Forecasts** consumption with two models: **XGBoost** and **Prophet**, and compares them.
- **Explains** the XGBoost predictions with **SHAP**.
- **Tracks** every training run with **MLflow** (parameters, metrics, model registry)
  and can retrain the model every night with a scheduler.
- **Displays** the results in a **Streamlit** app with five pages.

## Architecture

```
RTE API (OAuth2) ──┐
ENTSO-E API (XML) ─┼──► clean.py ──► pipeline.py ──► SQLite (energy.db) ──► SQL views
Open-Meteo API ────┘                                        │
                                                            ▼
                                     XGBoost · Prophet · SHAP · MLflow
                                                            │
                                                            ▼
                                                     Streamlit app
```

## Project structure

```
projet-20-energy-consultant-portfolio-v2/
├── data/              # Data collection, cleaning and pipeline
│   ├── auth_rte.py        # OAuth2 token for the RTE API (cached until it expires)
│   ├── fetch_rte_oauth.py # Consumption, production and cross-border flows
│   ├── fetch_entsoe.py    # European demand (XML parsing)
│   ├── fetch_meteo.py     # Hourly weather
│   ├── clean.py           # Hourly dataset and features for machine learning
│   └── pipeline.py        # Runs everything and saves it to SQLite
├── sql/               # Database schema and views
├── models/            # XGBoost, Prophet, model comparison and SHAP
├── mlflow_tracking/   # Experiment tracking, model registry, daily retraining
├── app/               # Streamlit app (home page + 5 pages)
└── requirements.txt
```

## Tech stack

| Area | Tools |
|---|---|
| Language | Python |
| Data | pandas, NumPy, requests |
| Storage | SQLite |
| Machine learning | XGBoost, Prophet, scikit-learn |
| Explainability | SHAP |
| MLOps | MLflow, APScheduler |
| Visualisation | Streamlit, Plotly, Matplotlib |

## Features created for the model

| Feature | Meaning |
|---|---|
| `heure_sin`, `heure_cos` | Hour of the day as a circle, so 23:00 is close to 00:00 |
| `mois_sin`, `mois_cos` | Month as a circle, so December is close to January |
| `est_weekend`, `est_hiver` | Weekend and winter flags |
| `conso_lag_48h`, `conso_lag_7j` | Consumption 48 hours and 7 days earlier |
| `conso_rolling_48h` | Average of the previous 48 hours (the current hour is excluded to avoid data leakage) |
| `temperature` | Hourly temperature in Paris |

## Getting started

### 1. Install the dependencies

```bash
pip install -r requirements.txt
```

### 2. Add your API keys

Create a `.env` file at the root of the project. It is ignored by Git, so your keys stay private.

```
RTE_CLIENT_ID=your_rte_client_id
RTE_CLIENT_SECRET=your_rte_client_secret
ENTSOE_API_KEY=your_entsoe_key
```

- RTE keys: create a free account on [data.rte-france.com](https://data.rte-france.com) and subscribe to the consumption, actual generation and physical flows APIs.
- ENTSO-E key: request access on the [Transparency Platform](https://transparency.entsoe.eu).
- Open-Meteo does not need a key.

### 3. Run the project

From the project folder, run the steps in this order:

```bash
python data/pipeline.py               # collect, clean and store the last 30 days
python models/train_xgboost.py        # train XGBoost and log the run in MLflow
python models/forecast_prophet.py     # train Prophet and forecast the next 7 days
python models/evaluate.py             # compare the two models
python models/shap_explain.py         # create the SHAP charts
python mlflow_tracking/experiments.py # copy the MLflow runs into SQLite
streamlit run app/main.py             # open the web app
```

Optional: `python mlflow_tracking/scheduler.py` retrains the model every day at 3:00 a.m.

## The Streamlit app

| Page | Content |
|---|---|
| Home | Key figures and an overview of the platform |
| Dashboard | Consumption over time, energy mix, link between temperature and consumption |
| Europe | Demand in France, Germany and Spain |
| Forecasts | Actual vs predicted values for XGBoost and Prophet, 7-day forecast |
| Anomalies | Unusual consumption values (Z-score) and their SHAP explanation |
| MLOps | Training history, metric comparison, model registry |

## Design choices

- **Robust pipeline**: if ENTSO-E or the weather API fails, the pipeline shows the error and
  continues with the other sources. Without RTE consumption data, it stops, because nothing else makes sense without it.
- **No silent errors**: every HTTP request has a timeout, and API errors are turned into clear messages.
- **Secure**: no secret is written in the code. Every key comes from the `.env` file.
- **Safe SQL**: all queries use parameters instead of values pasted into the SQL text.
- **Time zones**: all dates are stored in Paris local time, so the data from the three sources lines up hour by hour.

## Limitations and next steps

- The weather archive is published with a delay of a few days, so the data stops 5 days before today.
- XGBoost and Prophet are not yet tested on exactly the same period, so their scores are not fully comparable.
- `taux_co2` (carbon intensity) is an empty column for now. It is ready for a future data source.
- Next ideas: add French public holidays and temperature to Prophet, and use time-series cross-validation.

## Author

**Tony** — Energy data portfolio ([GitHub](https://github.com/TonyTTP/portfolio_data_energie))
