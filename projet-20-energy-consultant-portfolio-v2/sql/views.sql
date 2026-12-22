DROP VIEW IF EXISTS v_ml_ready;
DROP VIEW IF EXISTS v_kpis_td20;
DROP VIEW IF EXISTS v_europe_compare;
DROP VIEW IF EXISTS v_dashboard_td20;

CREATE VIEW v_dashboard_td20 AS
SELECT
    e.date_heure,
    e.consommation,
    e.nucleaire,
    e.eolien,
    e.solaire,
    e.hydraulique,
    e.bioenergies,
    ROUND(
        COALESCE(
            e.part_enr_pct,
            (
                (
                    COALESCE(e.eolien, 0)
                    + COALESCE(e.solaire, 0)
                    + COALESCE(e.hydraulique, 0)
                    + COALESCE(e.bioenergies, 0)
                ) / NULLIF(e.consommation, 0)
            ) * 100
        ),
        1
    ) AS part_enr_pct,
    e.taux_co2,
    e.heure,
    e.mois,
    e.est_weekend,
    e.est_hiver,
    e.heure_sin,
    e.heure_cos,
    e.mois_sin,
    e.mois_cos,
    e.conso_lag_48h,
    e.conso_lag_7j,
    e.conso_rolling_48h,
    m.temperature,
    m.precipitation
FROM eco2mix AS e
LEFT JOIN meteo AS m
    ON e.date_heure = m.time
    AND m.ville = 'Paris'
WHERE e.consommation IS NOT NULL;

CREATE VIEW v_kpis_td20 AS
SELECT
    ROUND(AVG(consommation), 0) AS conso_moy,
    ROUND(MAX(consommation), 0) AS conso_max,
    ROUND(MIN(consommation), 0) AS conso_min,
    ROUND(AVG(part_enr_pct), 1) AS part_enr_moy,
    ROUND(AVG(taux_co2), 1) AS co2_moyen,
    COUNT(*) AS nb_mesures
FROM v_dashboard_td20;

CREATE VIEW v_europe_compare AS
SELECT
    pays,
    ROUND(AVG(load_mw), 0) AS conso_moy_mw,
    ROUND(MAX(load_mw), 0) AS conso_max_mw,
    COUNT(*) AS nb_points
FROM entsoe_load
WHERE load_mw IS NOT NULL
GROUP BY pays
ORDER BY conso_moy_mw DESC;

CREATE VIEW v_ml_ready AS
SELECT
    date_heure,
    consommation AS conso_mw,
    heure_sin,
    heure_cos,
    mois_sin,
    mois_cos,
    est_weekend,
    est_hiver,
    conso_lag_48h,
    conso_lag_7j,
    conso_rolling_48h,
    temperature,
    part_enr_pct
FROM v_dashboard_td20
WHERE conso_lag_48h IS NOT NULL
    AND conso_lag_7j IS NOT NULL
    AND conso_rolling_48h IS NOT NULL
    AND temperature IS NOT NULL;
