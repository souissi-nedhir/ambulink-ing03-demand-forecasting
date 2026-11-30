# Test Pratique PFE — ING-03 : Analyse prédictive et positionnement de la flotte (AmbuLink)

**Candidature commune (binôme) :** **Souissi Mohamed Nedhir** & **Mahdi Hamrouni**  
**Projet visé :** `ING-03 – Analyse prédictive et positionnement de la flotte`  
**Données :** 100 % synthétiques et fictives (`seed = 42`), utilisant exclusivement des noms de zones génériques (`Zone_A` à `Zone_E`).

---

## 1. Objectif du test pratique

Conformément à l'énoncé du test pratique AmbuLink :
1. Générer un fichier CSV d'environ **3 mois de missions fictives** au format exact `date,heure,zone` ([data/missions.csv](data/missions.csv)).
2. **Prédire le nombre de missions de la semaine suivante (`W14`) par zone**.
3. **Présenter un graphique** synthétisant l'historique et les prévisions.
4. **Expliquer le choix de la méthode** de prévision à l'aide d'une démarche rigoureuse et reproductible.

> **Rapport PDF autonome :** Un rapport complet prêt à être consulté seul est disponible dans [outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf](outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf).

---

## 2. Résultat principal : Prévisions pour la semaine suivante (`W14` : 30 nov. – 06 déc. 2026)

Méthode retenue après validation temporelle glissante (`W05` à `W13`) : **Moyenne mobile sur 4 semaines (`Moving_Average_4W` / MM-4S)**.

| Zone fictive | Moyenne historique (`W01–W13`) | Observé récent (`W13`) | Prévision `W14` (exacte) | Prévision `W14` (arrondie) | Part de la demande prévue `W14` (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `Zone_A` | 139.31 | 159 | **149.00** | **149** | 37.51 % |
| `Zone_B` | 97.00 | 99 | **99.25** | **99** | 24.98 % |
| `Zone_C` | 77.08 | 73 | **83.75** | **84** | 21.08 % |
| `Zone_D` | 59.62 | 69 | **56.25** | **56** | 14.16 % |
| `Zone_E` | 11.23 | 14 | **9.00** | **9** | 2.27 % |
| **Total (5 zones)** | **384.24** | **414** | **397.25** | **397** | **100.00 %** |

![Prévision du nombre de missions de la semaine suivante (W14) par zone](outputs/figures/forecast_next_week_by_zone.png)

*Interprétation opérationnelle prudente :* La colonne « Part de la demande prévue `W14` (%) » exprime uniquement le poids relatif de chaque zone dans la demande totale prévue. Aucune hypothèse non fournie sur la taille réelle d'une flotte ou la capacité des véhicules n'est ajoutée.

---

## 3. Construction du jeu de données fictif et analyse exploratoire

- **Période simulée :** du **31 août 2026 (lundi)** au **29 novembre 2026 (dimanche)**, soit **91 jours consécutifs**. Il s'agit d'une approximation propre de trois mois alignée sur **13 semaines complètes du lundi au dimanche (`W01` à `W13`)**, ce qui élimine tout biais de semaine incomplète aux extrémités.
- **Schéma brut :** [data/missions.csv](data/missions.csv) contient **4 995 missions fictives** triées chronologiquement avec l'en-tête exact `date,heure,zone`.
- **Grille journalière complète (455 combinaisons) :** Avant toute analyse ou modélisation, les événements sont agrégés sur le produit cartésien complet **91 dates × 5 zones = 455 lignes** ([outputs/tables/daily_zone_grid.csv](outputs/tables/daily_zone_grid.csv)), en conservant explicitement les **20 jours à zéro mission** observés dans `Zone_E`.
- **Dynamiques synthétiques (`seed = 42`) :** Comptages journaliers tirés selon une loi Gamma-Poisson avec niveaux de base distincts selon la zone, saisonnalité hebdomadaire (jour de la semaine) et légère dérive linéaire positive sur `Zone_A` et `Zone_B`, contre des niveaux stationnaires sur `Zone_C`, `Zone_D` et `Zone_E` (faible volume).

| Zone | Total missions (91 j) | Part (%) | Moyenne / jour | Jours à 0 mission | Moyenne / sem. (`W01–W13`) | Écart-type hebdo. | Min – Max hebdo. | Pente linéaire (miss./sem.) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Zone_A` | 1 811 | 36.26 % | 19.90 | 0 | 139.31 | 12.17 | 123 – 159 | +1.82 |
| `Zone_B` | 1 261 | 25.25 % | 13.86 | 0 | 97.00 | 12.30 | 61 – 106 | +1.55 |
| `Zone_C` | 1 002 | 20.06 % | 11.01 | 0 | 77.08 | 9.73 | 61 – 94 | +0.67 |
| `Zone_D` | 775 | 15.52 % | 8.52 | 0 | 59.62 | 7.59 | 47 – 70 | -0.35 |
| `Zone_E` | 146 | 2.92 % | 1.60 | 20 | 11.23 | 4.19 | 5 – 17 | -0.13 |

![Profils hebdomadaires par zone](outputs/figures/eda_weekday_profile.png)

---

## 4. Choix et justification de la méthode de prévision

### 4.1 Trois approches compréhensibles évaluées
Chaque méthode prédit les 7 jours de la semaine cible à partir du seul passé disponible, puis additionne ces 7 prévisions journalières pour obtenir le total hebdomadaire par zone :
1. **Naïf saisonnier (`Seasonal_Naive` / S-1) :** chaque jour de la semaine suivante reprend la valeur du même jour de la semaine précédente ($\hat{Y}_{z,W+1} = Y_{z,W}$).
2. **Moyenne mobile sur 4 semaines (`Moving_Average_4W` / MM-4S) :** chaque jour est prédit par la moyenne des 4 derniers mêmes jours de la semaine ($\hat{Y}_{z,W+1} = \frac{1}{4}\sum_{k=1}^{4} Y_{z,W+1-k}$).
3. **Holt-Winters additif à saisonnalité hebdomadaire (`Holt_Winters_Weekly`, période = 7 jours) :** lissage exponentiel estimant niveau, tendance linéaire et profil des 7 jours de la semaine uniquement sur la fenêtre d'entraînement.

### 4.2 Protocole de backtesting glissant (`W05` à `W13`)
- **Fenêtre croissante stricte (zéro fuite temporelle) :**
  - Pli 1 : entraînement sur `W01–W04` (4 semaines complètes = 28 jours) → test sur `W05`.
  - Extension pli par pli jusqu'au Pli 9 : entraînement sur `W01–W12` (84 jours) → test sur `W13`.
  - Total : **9 plis × 5 zones = 45 prévisions hebdomadaires hors-échantillon**.
- **Métriques :** priorité à la **MAE hebdomadaire** (en nombre de missions) et au **WAPE hebdomadaire** ($\sum |\hat{Y}-Y| / \sum Y$, robuste aux petits volumes de `Zone_E` contrairement au MAPE), complétés par la **RMSE hebdomadaire**.

| Rang | Méthode | Évaluations (`W05–W13`) | MAE hebdomadaire | WAPE hebdomadaire | RMSE hebdomadaire (suppl.) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **#1** | **Moyenne mobile 4 semaines (`Moving_Average_4W`)** | 45 | **7.244** | **9.29 %** | **9.395** |
| #2 | Naïf saisonnier (`Seasonal_Naive`) | 45 | 8.244 | 10.58 % | 10.563 |
| #3 | Holt-Winters additif (`Holt_Winters_Weekly`, 7j) | 45 | 9.178 | 11.77 % | 11.314 |

![Comparaison du backtesting glissant W05 à W13](outputs/figures/backtesting_comparison.png)

### 4.3 Pourquoi retenir la Moyenne mobile 4 semaines (`MM-4S`) ?
1. **Compromis biais-variance optimal à court historique (13 semaines) :** `MM-4S` réduit l'erreur absolue globale (MAE et WAPE) de **12,1 %** par rapport au Naïf saisonnier et de **21,1 %** par rapport à Holt-Winters. Alors que le modèle naïf reproduit intégralement le bruit aléatoire de la dernière semaine, le lissage sur 4 semaines amortit efficacement les fluctuations de comptage.
2. **Lecture nuancée par zone :** Sur `Zone_A` (fort volume ~139 missions/semaine et dérive régulière de +1,82 mission/semaine), **Holt-Winters obtient la meilleure MAE (8,94 contre 9,61 pour MM-4S)** car le rapport signal/bruit suffit à estimer la pente. En revanche, sur les zones stationnaires ou à faible volume (`Zone_C`, `Zone_D`, `Zone_E`) et dans les premiers plis (`W05–W07`, 28 à 42 jours d'apprentissage), l'estimation jointe du niveau, de la tendance et des 7 coefficients saisonniers pénalise Holt-Winters par variance d'estimation.
3. **Transparence et reproductibilité :** Sur 3 mois de données, `MM-4S` est immédiatement vérifiable, sans hyperparamètre instable, tout en capturant le niveau récent de chaque zone. Dans un déploiement réel disposant de 6 à 12+ mois d'historique, une réévaluation vers Holt-Winters amorti ou un modèle de comptage (régression de Poisson) serait naturelle pour les zones à tendance marquée.

---

## 5. Structure du dépôt et reproductibilité

```text
.
├── data/
│   └── missions.csv                                                     # CSV brut : date,heure,zone (4 995 lignes)
├── outputs/
│   ├── figures/
│   │   ├── eda_weekday_profile.png
│   │   ├── backtesting_comparison.png
│   │   └── forecast_next_week_by_zone.png
│   ├── tables/
│   │   ├── daily_zone_grid.csv                                          # Grille complète 455 lignes (incl. jours à 0)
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

### Exécution complète et tests automatisés

```bash
# 1. Installer les dépendances
pip install -r requirements.txt

# 2. Régénérer le CSV, les tableaux, les graphiques et le rapport PDF
python run_pipeline.py

# 3. Exécuter la suite de tests automatisés
python -m unittest discover -s tests -v
```
