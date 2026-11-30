# Test Pratique PFE — ING-03 : Analyse prédictive et positionnement de la flotte (AmbuLink)

**Candidature en binôme :** **Souissi Mohamed Nedhir** & **Mahdi Hamrouni**  
**Sujet :** `ING-03 – Analyse prédictive et positionnement de la flotte`  
**Données :** 100 % synthétiques et fictives (`seed = 42`), avec des noms de zones génériques (`Zone_A` à `Zone_E`).

---

## 1. Objectif du test

Ce dépôt répond aux quatre points demandés dans le test pratique AmbuLink :
1. Générer environ **3 mois de missions fictives** dans un fichier CSV au format `date,heure,zone` ([data/missions.csv](data/missions.csv)).
2. **Prédire le nombre de missions de la semaine suivante (`W14`) par zone**.
3. **Présenter un graphique** montrant l'historique et les prévisions.
4. **Expliquer simplement le choix de la méthode** à partir d'un test sur les semaines passées.

> **Rapport PDF complet :** [outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf](outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf)

---

## 2. Prévisions pour la semaine suivante (`W14` : 30 nov. – 06 déc. 2026)

Méthode retenue sur l'ensemble des 5 zones : **Moyenne mobile 4 semaines**.

| Zone fictive | Moyenne historique (`W01–W13`) | Observé en `W13` | Prévision `W14` (exacte) | Prévision `W14` (arrondie) | Part du total prévu `W14` (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `Zone_A` | 139.31 | 159 | **149.00** | **149** | 37.51 % |
| `Zone_B` | 97.00 | 99 | **99.25** | **99** | 24.98 % |
| `Zone_C` | 77.08 | 73 | **83.75** | **84** | 21.08 % |
| `Zone_D` | 59.62 | 69 | **56.25** | **56** | 14.16 % |
| `Zone_E` | 11.23 | 14 | **9.00** | **9** | 2.27 % |
| **Total (5 zones)** | **384.24** | **414** | **397.25** | **397** | **100.00 %** |

![Prévision des missions de la semaine suivante (W14) par zone](outputs/figures/forecast_next_week_by_zone.png)

---

## 3. Jeu de données fictif et analyse exploratoire

- **Période simulée :** du **31 août 2026 (lundi)** au **29 novembre 2026 (dimanche)**, soit **91 jours consécutifs** (environ trois mois découpés en **13 semaines complètes du lundi au dimanche**, de `W01` à `W13`, pour éviter d'avoir des semaines coupées aux extrémités).
- **Fichier CSV brut :** [data/missions.csv](data/missions.csv) regroupe **4 995 missions fictives** triées dans l'ordre chronologique avec les colonnes exactes `date,heure,zone`.
- **Tableau journalier complet (455 lignes) :** avant de calculer les moyennes et les prévisions, nous construisons le tableau complet des **455 paires (91 jours × 5 zones)** ([outputs/tables/daily_zone_grid.csv](outputs/tables/daily_zone_grid.csv)) en mettant `0` les jours où aucune mission n'a eu lieu (**20 jours à zéro mission** dans `Zone_E`).
- **Tirage aléatoire (`seed = 42`) :** chaque jour, le nombre de missions d'une zone est tiré avec une loi **Gamma-Poisson** — c'est une loi qui tire un nombre entier autour d'une moyenne attendue, mais en laissant un peu plus de variation d'un jour à l'autre qu'une simple loi de Poisson. `Zone_A` et `Zone_B` ont une légère hausse au fil des semaines, tandis que `Zone_C`, `Zone_D` et `Zone_E` restent stables.

| Zone | Total missions (91 j) | Part (%) | Moyenne / jour | Jours à 0 mission | Moyenne / sem. (`W01–W13`) | Écart-type hebdo. | Min – Max hebdo. | Pente (miss./sem.) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Zone_A` | 1 811 | 36.26 % | 19.90 | 0 | 139.31 | 12.17 | 123 – 159 | +1.82 |
| `Zone_B` | 1 261 | 25.25 % | 13.86 | 0 | 97.00 | 12.30 | 61 – 106 | +1.55 |
| `Zone_C` | 1 002 | 20.06 % | 11.01 | 0 | 77.08 | 9.73 | 61 – 94 | +0.67 |
| `Zone_D` | 775 | 15.52 % | 8.52 | 0 | 59.62 | 7.59 | 47 – 70 | -0.35 |
| `Zone_E` | 146 | 2.92 % | 1.60 | 20 | 11.23 | 4.19 | 5 – 17 | -0.13 |

![Missions par jour de la semaine](outputs/figures/eda_weekday_profile.png)

### Répartition selon l'heure de la journée

Sur les 4 995 missions du fichier CSV, près des trois quarts des interventions (**73,4 %**) ont lieu entre **08h et 19h**, avec un pic le matin à **09h (351 missions)** et un second rebond l'après-midi à **17h (329 missions)**. Le créneau nocturne **00h–05h** est beaucoup plus creux (**7,9 %** du total, avec un minimum de **46 missions à 02h**).

![Répartition horaire des missions](outputs/figures/missions_by_hour.png)

---

## 4. Choix de la méthode de prévision

### 4.1 Les trois méthodes comparées

Chaque méthode prédit les 7 prochains jours d'une zone à partir des semaines déjà écoulées, puis additionne ces 7 jours pour donner le total de la semaine suivante :

1. **Dernière semaine** : `prévision d'un jour = missions du même jour la semaine précédente` (donc `prévision de la semaine = total de la dernière semaine`).
2. **Moyenne mobile 4 semaines** : `prévision d'un jour = moyenne de ce même jour sur les 4 dernières semaines` (donc `prévision de la semaine = moyenne des 4 dernières semaines`).
3. **Holt-Winters** : `prévision = niveau récent + pente + écart habituel du jour de la semaine`. Concrètement, Holt-Winters met à jour progressivement le niveau moyen, la pente (hausse ou baisse) et l'écart de chaque jour de la semaine en donnant plus de poids aux semaines récentes.

### 4.2 Test sur les semaines `W05` à `W13`

Pour comparer ces trois approches honnêtement, nous les testons semaine par semaine de **`W05` à `W13`** (9 semaines × 5 zones = **45 évaluations**) :
- Pour prédire `W05`, on n'utilise que `W01` à `W04` (4 semaines complètes).
- Puis on avance d'une semaine à chaque étape jusqu'à prédire `W13` à partir de `W01` à `W12`, sans jamais utiliser les données futures.
- Nous regardons en priorité l'erreur moyenne en nombre de missions (**MAE hebdomadaire**) et en pourcentage du volume total (**WAPE hebdomadaire**, plus adapté que le MAPE qui gonfle artificiellement les erreurs sur une petite zone comme `Zone_E`), avec la **RMSE** en complément.

| Rang | Méthode | Évaluations (`W05–W13`) | MAE hebdomadaire | WAPE hebdomadaire | RMSE hebdomadaire (complément) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **#1** | **Moyenne mobile 4 semaines** | 45 | **7.244** | **9.29 %** | **9.395** |
| #2 | Dernière semaine | 45 | 8.244 | 10.58 % | 10.563 |
| #3 | Holt-Winters | 45 | 9.178 | 11.77 % | 11.314 |

| Zone | MAE — Dernière semaine | MAE — Moyenne mobile 4 semaines | MAE — Holt-Winters | Meilleure méthode sur la zone |
| :--- | :---: | :---: | :---: | :--- |
| `Zone_A` | 11.44 | 9.61 | **8.94** | Holt-Winters |
| `Zone_B` | **4.56** | 5.19 | 7.75 | Dernière semaine |
| `Zone_C` | **10.44** | 10.58 | 13.06 | Dernière semaine |
| `Zone_D` | 8.67 | **6.92** | 9.83 | Moyenne mobile 4 semaines |
| `Zone_E` | 6.11 | **3.92** | 6.31 | Moyenne mobile 4 semaines |

![Backtesting des 3 méthodes sur W05 à W13](outputs/figures/backtesting_comparison.png)

### 4.3 Pourquoi choisir la Moyenne mobile 4 semaines ?

- Sur l'ensemble de nos données, la **Moyenne mobile 4 semaines** est le meilleur choix global (`MAE = 7,24` missions/semaine, `WAPE = 9,29 %`), car **elle réduit l'effet du bruit d'une semaine isolée** tout en restant immédiate à expliquer et à vérifier.
- En revanche, il ne faut pas exagérer son avance : **l'écart global reste petit (`MAE de 7,24 contre 8,24`) sur 45 évaluations**, et elle n'arrive en tête que sur **2 zones sur 5 (`Zone_D` et `Zone_E`)**.
- Dans le détail, **Holt-Winters gagne sur `Zone_A`** (`8,94` contre `9,61`), où le volume est élevé et la hausse régulière, tandis que **Dernière semaine gagne sur `Zone_B`** (`4,56` contre `5,19`) et de très peu sur **`Zone_C`** (`10,44` contre `10,58`). À l'inverse, sur seulement 4 à 12 semaines d'historique, Holt-Winters doit estimer beaucoup de paramètres à la fois et se trompe davantage sur les zones plus bruitées (`Zone_C`, `Zone_D`, `Zone_E`). Retenir la **Moyenne mobile 4 semaines** comme règle unique est donc un choix de simplicité et de régularité sur un petit historique de 3 mois.

---

## 5. Limites et hypothèses

- **Données synthétiques :** comme le fichier CSV est généré artificiellement, le backtest reflète les règles de notre propre générateur et non de véritables interventions terrain.
- **Échantillon de test réduit :** l'évaluation ne porte que sur **9 semaines (`W05` à `W13`, 45 prévisions)**, ce qui reste court pour départager définitivement des méthodes proches.
- **Retard en cas de tendance :** la Moyenne mobile 4 semaines réagit avec retard quand une zone monte ; par exemple, sur `Zone_A`, elle prévoit **149 missions** en `W14`, en dessous des **159 missions** observées en `W13`, alors que la zone progresse sur la période.
- **Aucune donnée de flotte ou de trajet :** nous ne disposons ni du nombre d'ambulances, ni de leur disponibilité, ni des temps de route entre zones. Nous indiquons donc uniquement la part en pourcentage de chaque zone dans la demande prévue, sans proposer d'affectation d'ambulances.

---

## 6. Structure du dépôt et exécution

```text
.
├── data/
│   └── missions.csv                                                     # CSV brut : date,heure,zone (4 995 lignes)
├── outputs/
│   ├── figures/
│   │   ├── eda_weekday_profile.png
│   │   ├── missions_by_hour.png
│   │   ├── backtesting_comparison.png
│   │   └── forecast_next_week_by_zone.png
│   ├── tables/
│   │   ├── daily_zone_grid.csv                                          # Tableau complet 455 lignes (incl. jours à 0)
│   │   ├── eda_zone_summary.csv
│   │   ├── weekly_missions_by_zone.csv
│   │   ├── backtest_metrics_summary.csv
│   │   ├── backtest_metrics_by_zone.csv
│   │   ├── backtest_weekly_predictions.csv
│   │   └── forecast_week14_by_zone.csv
│   └── Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf         # Rapport PDF autonome
├── src/
│   ├── config.py
│   ├── data_generator.py
│   ├── eda.py
│   ├── forecasting.py
│   ├── backtesting.py
│   ├── visualization.py
│   └── report_pdf.py
├── tests/
│   └── test_pipeline.py
├── run_pipeline.py
└── requirements.txt
```

### Commandes pour tout relancer

```bash
pip install -r requirements.txt
python run_pipeline.py
python -m unittest discover -s tests -v
```
