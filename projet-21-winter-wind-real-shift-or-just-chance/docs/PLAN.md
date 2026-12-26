# PLAN · TD21 : le vent d'hiver a-t-il vraiment changé ?

État au 2026-12-26. **Tout se code dans `notebooks/`.** Coche au fur et à mesure.

- Chaque notebook suit des sections courtes : objectif, code, résultat attendu, conclusion.
- Avant chaque commit : **Restart & Run All**, sans erreur, puis sauvegarde.
- Une branche par étape, jamais de travail sur `main`.

## Déjà fait

- [x] Fichier eCO2mix téléchargé dans `data/raw/`.
- [x] Chemins des dossiers : première cellule de `00_scope.ipynb`.
- [x] Squelettes des 10 notebooks (à compléter).

## Vue d'ensemble

| Ordre | Notebook | But |
|---|---|---|
| 0 | `00_scope.ipynb` | Fixer le périmètre avant tout calcul |
| 1 | `01_source_eco2mix.ipynb` | Obtenir et connaître les données éoliennes |
| 2 | `01_source_rte_capacity.ipynb` | Obtenir et connaître la capacité installée |
| 3 | `02_bronze_raw.ipynb` | Figer et dater les fichiers bruts |
| 4 | `03_silver_clean.ipynb` | Produire une table propre et contrôlée |
| 5 | `04_gold_kpis.ipynb` | Calculer le facteur de charge par hiver |
| 6 | `05_model_test.ipynb` | Dire si l'écart dépasse le hasard |
| 7 | `06_report.ipynb` | Répondre au responsable des achats |
| 8 | `07_dashboard.ipynb` | Explorer les résultats de façon interactive |
| 9 | `08_run_all.ipynb` | Tout relancer en une fois |

## Étape 0 · `00_scope.ipynb` · branche `docs/scope`

- [ ] Constantes : bornes de l'hiver (mois et jour), hivers étudiés, hiver testé, nom des fichiers.
- [ ] Au moins 2 autres définitions de l'hiver, pour tester la robustesse à l'étape 6.
- [ ] Journal des décisions en Markdown : choix, raison, date. Y noter l'ajout du dashboard, que le sujet place hors périmètre.
- [ ] Contrôle : la liste des hivers contient bien le premier et le dernier voulus.

Les autres notebooks réutilisent ces constantes : elles ne sont écrites qu'ici.

Commit : `docs(scope): record perimeter and winter definition`

## Étape 1 · `01_source_eco2mix.ipynb` · branche `feat/source`

- [ ] Premier regard : taille, colonnes, période, statut des données, pas de temps selon les années.
- [ ] `telecharger(...)` : récupérer le fichier sans le modifier.
- [ ] Journal des données : source, identifiant, date d'extraction, anomalies vues.

Commit : `feat(source): add eco2mix download and first look`

## Étape 2 · `01_source_rte_capacity.ipynb` · branche `feat/source`

- [ ] `telecharger(...)` pour le registre et les chiffres clés RTE.
- [ ] Premier regard : dates de mise en service et de retrait, éolien en mer, parcs manquants.
- [ ] Journal des données : source, version, limites.

Commit : `feat(source): add RTE capacity download and first look`

## Étape 3 · `02_bronze_raw.ipynb` · branche `feat/bronze`

- [ ] `figer(...)` : copie datée et inchangée, sans jamais écraser une version.
- [ ] Une fonction qui compare deux versions et liste les valeurs modifiées.
- [ ] Contrôles : copie identique à l'original, version figée protégée, changement détecté sur un petit exemple.

Commits : `feat(bronze): freeze raw files with extraction date` · `feat(bronze): compare two versions`

## Étape 4 · `03_silver_clean.ipynb` · branche `feat/silver`

- [ ] `nettoyer(...)` : types, UTC, doublons, trous, éolien France, pas de temps commun, statut.
- [ ] Capacité en service dans le temps, au prorata des jours de service de chaque parc.
- [ ] Jointure entre production et capacité.
- [ ] Requêtes SQL de qualité (DuckDB, dans le notebook) qui renvoient 0 ligne : doublons, valeurs manquantes, trous, valeurs impossibles.
- [ ] Contrôles sur petits cas connus : doublon, trou, changement d'heure, prorata.

Commits : `feat(silver): clean eco2mix wind data` · `feat(silver): join installed capacity` · `test(silver): add quality checks`

## Étape 5 · `04_gold_kpis.ipynb` · branche `feat/gold`

- [ ] Requête SQL principale : une ligne par hiver, avec production, capacité moyenne, facteur de charge, complétude et statut.
- [ ] Même calcul pour les autres définitions de l'hiver.
- [ ] Requête SQL d'analyse avec une fonction de fenêtre : évolution d'un hiver à l'autre.
- [ ] Totaux annuels comparés aux valeurs SDES sur au moins 3 ans, écarts expliqués.
- [ ] Contrôles : facteur de charge calculé à la main, dates proches des bornes, hiver incomplet signalé.

Commits : `feat(gold): compute load factor per winter` · `feat(gold): check annual totals against SDES`

## Étape 6 · `05_model_test.ipynb` · branche `feat/model`

- [ ] $H_0$, $H_1$ et la métrique, écrites avant tout calcul.
- [ ] Référence : moyenne des hivers passés, sans l'hiver testé.
- [ ] Une fonction qui renvoie l'écart, son intervalle de confiance et la p-value.
- [ ] Vérification des hypothèses, surtout la dépendance entre observations voisines.
- [ ] Sensibilité : au moins 3 définitions de l'hiver, puis conclusion robuste ou non.
- [ ] Simulation avec un écart connu : combien de fois l'intervalle le contient-il ?
- [ ] Contrôles : hiver testé exclu, écart juste sur un cas connu, même graine et mêmes résultats.

Commits : `feat(model): estimate gap with interval` · `feat(model): test winter definition sensitivity` · `test(model): check interval coverage`

## Étape 7 · `06_report.ipynb` · branche `feat/report`

- [ ] La figure principale, enregistrée dans `reports/figures/`.
- [ ] Note d'une page pour le responsable des achats : réponse, confiance, recommandation, limites.
- [ ] Note de méthode courte pour l'analyste risque.
- [ ] La phrase unique pour le comité (section 9 du sujet) : une phrase, un chiffre, un niveau de confiance.

Commit : `feat(report): add main figure and notes`

## Étape 8 · `07_dashboard.ipynb` · branche `feat/dashboard`

Obligatoire (ton choix du 2026-12-26). Remplace l'application Streamlit. Lit uniquement les résultats gold et ceux du test.

- [ ] 2 ou 3 chiffres clés avec leur unité et leur écart à la référence.
- [ ] Graphique interactif du facteur de charge par hiver, avec la référence.
- [ ] Un filtre au maximum.
- [ ] Résultat du test et limites, en mots simples.

Commit : `feat(dashboard): add interactive results notebook`

## Étape 9 · `08_run_all.ipynb` · branche `feat/run-all`

- [ ] Exécuter les notebooks 00 à 07 dans l'ordre et s'arrêter à la première erreur.
- [ ] Contrôle : deux exécutions de suite donnent les mêmes résultats.
- [ ] `README.md` (en anglais) : question, réponse, lancement, limites. `requirements.txt` : librairies utilisées.

Commits : `feat(pipeline): run all notebooks in order` · `docs(readme): describe project and results`

## Points d'attention

1. **SQL.** Le notebook 04 renvoie encore aux fichiers de `sql/`. Écris plutôt tes requêtes directement dans une cellule.
2. **Dates d'hiver.** L'exemple décembre à février du squelette contredit ta décision n° 2 (mi-novembre à mi-février).
3. **Restart & Run All et bronze.** Refuser d'écraser un fichier ne doit pas faire planter le notebook à la deuxième exécution.
4. **Fichiers Python.** Supprimés le 2026-12-26 (`src/`, `app/`, `tests/`, `run_pipeline.py`), remplacés par les notebooks.
