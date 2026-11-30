# Brouillon d'e-mail de réponse — Test Pratique PFE AmbuLink (`ING-03`)

- **À :** `ambulink.contact@gmail.com`
- **Objet :** `Test PFE – ING-03 – Souissi Mohamed Nedhir & Mahdi Hamrouni`
- **Date limite :** Jeudi 3 décembre 2026 à 23h59

---

## Corps du message

Bonjour Monsieur Jarboui,

Nous vous remercions pour l'opportunité de réaliser ce test pratique dans le cadre de notre candidature commune (en binôme) au sujet **ING-03 – Analyse prédictive et positionnement de la flotte**.

Vous trouverez l'ensemble de notre travail (jeu de données CSV fictif `date,heure,zone` sur 91 jours / 13 semaines complètes, code Python reproductible, protocole de backtesting glissant sans fuite temporelle sur `W05–W13`, graphiques, tests automatisés et rapport PDF complet) sur notre dépôt GitHub public :

- **Lien GitHub public :** https://github.com/souissi-nedhir/ambulink-ing03-demand-forecasting
- **Rapport PDF autonome (également inclus dans le dépôt) :** `outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf`

### Résumé de notre démarche et des résultats (`W14` : 30 nov. – 06 déc. 2026)
- **Données synthétiques (`data/missions.csv`) :** 4 995 missions fictives générées sur 91 jours (`2026-08-31` au `2026-11-29`, 13 semaines complètes `W01–W13`) réparties sur 5 zones génériques (`Zone_A` à `Zone_E`), projetées sur la grille complète des 455 combinaisons `(date, zone)` incluant les jours à zéro mission.
- **Choix méthodologique :** Comparaison hors-échantillon de trois approches interprétables (*Naïf saisonnier S-1*, *Moyenne mobile sur 4 semaines*, *Holt-Winters additif à saisonnalité de 7 jours*) par validation à fenêtre croissante sur `W05–W13` (45 évaluations zone-semaine). La **Moyenne mobile sur 4 semaines** obtient la meilleure performance globale (**MAE = 7,24 missions/semaine**, **WAPE = 9,29 %**), offrant le meilleur compromis biais-variance sur un historique de 3 mois.
- **Prévisions pour la semaine suivante (`W14`) :**
  - `Zone_A` : **149 missions** (149,00 — 37,51 %)
  - `Zone_B` : **99 missions** (99,25 — 24,98 %)
  - `Zone_C` : **84 missions** (83,75 — 21,08 %)
  - `Zone_D` : **56 missions** (56,25 — 14,16 %)
  - `Zone_E` : **9 missions** (9,00 — 2,27 %)
  - **Total prévu (`W14`) : 397 missions** (397,25)

Nous restons à votre entière disposition pour échanger sur notre démarche lors d'un entretien.

Cordialement,

**Souissi Mohamed Nedhir & Mahdi Hamrouni**
