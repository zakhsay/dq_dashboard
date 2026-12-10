-# Guide Power BI — Rapport « Data Quality Référentiel client »

Ce guide décrit la construction du rapport, pas à pas : import des données, modèle en étoile, mesures DAX, thème, puis
les 8 pages d'analyse et la page de détail (drill-through).

Fichiers utilisés :

| Fichier | Contenu |
|---|---|
| `data/*.csv` | Export des tables DQ (`python -m dq_engine run --export`) |
| `relations.tmdl` | 19 relations du modèle |
| `mesures.tmdl` | 69 mesures DAX avec formats et dossiers d'affichage (table `_Mesures`) |
| `mesures.dax` | Mêmes mesures, pour la vue de requête DAX |
| `theme_dq.json` | Thème (couleurs, polices) |

Prérequis : Power BI Desktop (version 2024 ou ultérieure), avec la **vue TMDL** activée
(*Fichier > Options > Fonctionnalités en préversion > Vue TMDL*).

---

## 1. Import des données

### Option A — Base SQL Server (production)

*Accueil > SQL Server* · Serveur `(localdb)\MSSQLLocalDB` (ou celui de `config.yaml`) · Base `DQ_BANK` · Mode **Import**.
Sélectionnez les 11 tables :

`DQ_RULE`, `DQ_SNAPSHOT`, `DQ_SNAPSHOT_CLIENT`, `DQ_DETAIL`, `DQ_ANOMALY`, `DQ_ALERT`, `DQ_CORRECTION`,
`DQ_RUN_LOG`, `DIM_SNAPSHOT`, `DIM_SEGMENT`, `REF_AGENCE`.

> Les tables `DIM_SNAPSHOT` et `DIM_SEGMENT` sont créées par `sql/ddl_sqlserver.sql` et alimentées par le moteur à
> chaque run.

### Option B — Fichiers CSV (démonstration)

Importez chacun des 11 fichiers de `powerbi/data` via *Accueil > Obtenir des données > Texte/CSV*
(n'utilisez pas le connecteur *Dossier*, qui fusionnerait les fichiers). Pour chaque fichier :
- Origine du fichier : **65001 : Unicode (UTF-8)** (les fichiers ont un BOM UTF-8) ;
- Délimiteur : virgule ;
- Renommez la requête avec le nom du fichier sans extension (`DQ_SNAPSHOT`, etc.).

### Types de colonnes (Power Query)

| Colonne(s) | Type |
|---|---|
| `snapshot_date`, `date_premiere_detection`, `date_derniere_detection`, `date_correction` | Date (paramètres régionaux *Anglais (États-Unis)* si la détection échoue sur le format ISO `yyyy-mm-dd`) |
| `debut`, `fin` (`DQ_RUN_LOG`) | Date/heure |
| `nb_*`, `anciennete_jours`, `ordre`, `gravite_ordre`, `snapshot_id`, `detail_id` | Nombre entier |
| `poids`, `seuil`, `valeur`, `valeur_precedente`, `score_dq`, `latitude`, `longitude`, `duree_s` | Nombre décimal |
| `auto_applicable`, `actif`, `est_dernier` | Vrai/Faux |
| Toutes les autres | Texte |

Fermez et appliquez.

---

## 2. Modèle

### 2.1 Relations

Vue **TMDL** > *Script* > collez le contenu de `relations.tmdl` > **Appliquer**.

Le modèle est en étoile :
- **Dimensions** : `DIM_SNAPSHOT`, `DQ_RULE`, `REF_AGENCE`, `DIM_SEGMENT` ;
- **Faits** : `DQ_SNAPSHOT`, `DQ_SNAPSHOT_CLIENT`, `DQ_DETAIL`, `DQ_ALERT`, `DQ_ANOMALY`, `DQ_CORRECTION`.

Toutes les relations sont **plusieurs-à-un, filtrage unidirectionnel** (dimension → fait).

**Avant d'appliquer le script**, supprimez les relations créées automatiquement à l'import (*Modélisation > Gérer les
relations*), en particulier celles qui partent de `DQ_RUN_LOG[run_id]` : la détection automatique relie les faits par
`run_id` et laisse `DIM_SNAPSHOT` isolée. Désactivez ensuite *Fichier > Options > Chargement des données > Détection
automatique des relations*. `DQ_RUN_LOG` doit rester **sans relation** (table de traçabilité).

Contrôle : `DIM_SNAPSHOT` doit être reliée à 4 faits (`DQ_SNAPSHOT`, `DQ_SNAPSHOT_CLIENT`, `DQ_DETAIL`, `DQ_ALERT`). Sans
ces relations, `[Nb Anomalies]` additionne tous les snapshots au lieu du dernier, et le segment de mois est sans effet.

> `DQ_ANOMALY` et `DQ_CORRECTION` ne sont volontairement **pas** reliées à `DIM_SNAPSHOT` : le registre porte ses propres
> dates (détection, correction), exploitées dans les mesures du dossier *6. Cycle de vie*. `DQ_CORRECTION` ne contient
> que les propositions du dernier run.

### 2.2 Mesures

1. *Accueil > Entrer des données* → table vide nommée `_Mesures` (une colonne quelconque) → *Charger*.
2. Vue **TMDL** > nouveau script > collez `mesures.tmdl` > **Appliquer**. Les 69 mesures sont créées avec leur format et
   leur dossier d'affichage ; la colonne technique de `_Mesures` est masquée.
3. `_Mesures` apparaît en tête du volet *Données* (icône de calculatrice).

Variante sans vue TMDL : vue de requête DAX > collez `mesures.dax` > *Exécuter* > *Mettre à jour le modèle avec les
modifications*. Les formats sont alors indiqués en commentaire au-dessus de chaque mesure.

**Principe clé : le snapshot courant.** `[Date Snapshot] = MAX(DIM_SNAPSHOT[snapshot_date])`. Sans sélection, toutes les
mesures portent donc sur le **dernier snapshot** ; un segment sur `DIM_SNAPSHOT[libelle_mois]` permet de revenir à une
situation passée. Sur un graphique dont l'axe est `DIM_SNAPSHOT`, chaque point est calculé pour son propre snapshot :
les mêmes mesures servent aux cartes et aux tendances. Les mesures `[... Précédent]` et `[Évolution ...]` comparent au
snapshot qui précède `[Date Snapshot]`.

### 2.3 Tris et mise en forme des colonnes

| Table | Colonne | Trier par |
|---|---|---|
| `DIM_SNAPSHOT` | `libelle_mois` | `ordre` |
| `DQ_RULE` | `gravite_libelle` | `gravite_ordre` |
| `DIM_SEGMENT` | `segment` | `ordre` |

Autres réglages :
- Catégorie de données de `REF_AGENCE[latitude]` / `[longitude]` : *Latitude* / *Longitude* ; `REF_AGENCE[ville]` : *Ville* ;
- *Ne pas résumer* sur toutes les colonnes numériques des dimensions (`poids`, `seuil`, `ordre`, `latitude`…) ;
- Masquez les clés et colonnes techniques dans les faits (`run_id`, `snapshot_id`, `detail_id`, `id`, `rule_id`,
  `agence_code`, `segment`, `snapshot_date` des tables de faits) : les visuels doivent utiliser les colonnes des
  dimensions ;
- Hiérarchie `REF_AGENCE` : `region` > `gouvernorat` > `agence_nom`.

### 2.4 Thème

*Affichage > Thèmes > Parcourir les thèmes* → `theme_dq.json`.

Code couleur commun à tout le rapport (repris par les mesures du dossier *9. Mise en forme*) :

| Couleur | Signification |
|---|---|
| Vert `#1E8E5A` | Objectif atteint (score ≥ 98,5 %, règle ≥ son seuil) |
| Ambre `#E0A100` | Zone de vigilance (score entre 97 % et 98,5 %) |
| Rouge `#C0392B` | Sous le seuil |
| Bleu nuit `#1F3A5F` | Couleur principale des séries neutres |

---

## 3. Structure commune des pages

Format de page : **16:9 (1280 × 720)**.

```
┌──────────────────────────────────────────────────────────────────────────┐
│ TITRE DE LA PAGE                       [Titre Situation]   [Segment mois] │  bandeau 0–60 px
├──────────────────────────────────────────────────────────────────────────┤
│ [Segments : Agence | Segment | Type client | Gravité]                    │  60–100 px
├──────────────────────────────────────────────────────────────────────────┤
│ carte KPI │ carte KPI │ carte KPI │ carte KPI │ carte KPI                 │  100–200 px
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│                  visuels d'analyse (2 à 4)                               │  200–720 px
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

- **Bandeau** : zone de texte (titre de page), carte sans titre affichant `[Titre Situation]`, segment
  `DIM_SNAPSHOT[libelle_mois]` en liste déroulante, **sélection unique**.
- **Segments** : `REF_AGENCE[agence_nom]`, `DIM_SEGMENT[segment]`, `DIM_SEGMENT[libelle_type]`, `DQ_RULE[gravite_libelle]`.
  *Affichage > Synchroniser les segments* : synchronisez le segment de mois et les quatre segments sur toutes les
  pages (sauf *Évolution*, où le mois n'a pas de sens, voir § 4.6).
- **Navigation** : *Insérer > Boutons > Navigateur > Navigateur de pages* en haut à gauche, ou un volet latéral.
- **Cartes KPI** : visuel *Carte (nouvelle)*, avec la mesure principale et en légende la mesure d'évolution ; couleur de
  la valeur par mise en forme conditionnelle *Valeur du champ* → `[Couleur Score]` ou `[Couleur Évolution]`.

---

## 4. Pages

### 4.1 Executive Summary

**Public** : direction, comité de gouvernance des données. **Question** : la qualité du référentiel est-elle au niveau
attendu, et dans quel sens évolue-t-elle ?

| Zone | Visuel | Champs |
|---|---|---|
| KPI 1 | Carte | `[Score DQ]` · légende `[Libellé Évolution Score]` · couleur `[Couleur Score]` |
| KPI 2 | Jauge | Valeur `[Score DQ]`, min 0,95, max 1, cible `[Objectif Score]` |
| KPI 3 | Carte | `[% Clients Conformes]` · légende `[Nb Clients]` |
| KPI 4 | Carte | `[Nb Anomalies]` · légende `[Évolution Anomalies %]` · couleur `[Couleur Évolution]` |
| KPI 5 | Carte | `[Nb Alertes Critiques]` (rouge si > 0) |
| Gauche | Graphique à barres groupées horizontales | Axe `DQ_RULE[dimension]` · valeur `[Score DQ]` · couleur des barres `[Couleur Score]` · ligne de référence constante 0,985 |
| Centre | Graphique en courbes | Axe `DIM_SNAPSHOT[libelle_mois]` · valeurs `[Score DQ]`, `[Objectif Score]` (pointillé) |
| Droite | Matrice | Lignes `DQ_RULE[domaine]` · valeurs `[Score DQ]`, `[Évolution Score (pts)]`, `[Nb Anomalies]`, `[Nb Règles Sous Seuil]` |
| Bas | Graphique à barres | Top 5 règles : axe `DQ_RULE[nom]` · valeur `[Nb Anomalies]` · filtre visuel *N premiers* = 5 par `[Nb Anomalies]` |

Interactions : *Format > Modifier les interactions* — la courbe d'évolution ne doit pas être filtrée par les clics sur
les barres de dimension (choisir *Aucun*) si l'on veut garder la tendance globale visible.

### 4.2 Identité

**Question** : les données d'identification des clients sont-elles complètes, valides et uniques ?

Filtre de page : `DQ_RULE[domaine]` = **Identité** (9 règles `ID_*`).

| Zone | Visuel | Champs |
|---|---|---|
| KPI | Cartes | `[Score Identité]`, `[Nb Anomalies]`, `[Nb Clients avec Anomalie]`, `[Nb Doublons à Fusionner]` |
| Gauche | Tableau des règles | `DQ_RULE[rule_id]`, `DQ_RULE[nom]`, `DQ_RULE[dimension]`, `DQ_RULE[gravite_libelle]`, `[Nb Contrôles]`, `[Nb Anomalies]`, `[Taux Conformité]`, `[Seuil Règle]`, `[Statut Règle]` · couleur de fond de `[Taux Conformité]` par `[Couleur Taux Règle]` |
| Droite haut | Histogramme empilé | Axe `DIM_SEGMENT[libelle_type]` (PP / PM) · légende `DQ_RULE[dimension]` · valeur `[Nb Anomalies]` |
| Droite bas | Carte | **Focus doublons** : `[Nb Anomalies]` filtré sur `ID_DOUBLON_PIECE` et `ID_DOUBLON_PROBABLE`, avec un tableau `DQ_CORRECTION[client_id]`, `[valeur_actuelle]`, `[valeur_proposee]` filtré sur `type_correction = FUSION_DOUBLON` |

Lecture : la règle `ID_DOUBLON_PROBABLE` repose sur une similarité floue (rapidfuzz, seuil dans `config.yaml`) ; ses
résultats sont des **présomptions** à valider, contrairement à `ID_DOUBLON_PIECE` (même pièce d'identité).

### 4.3 Réglementaire

**Question** : le référentiel respecte-t-il les obligations KYC / LCB-FT / FATCA ?

Filtre de page : `DQ_RULE[domaine]` = **Réglementaire** (16 règles `KYC_*`).

| Zone | Visuel | Champs |
|---|---|---|
| KPI | Cartes | `[Score Réglementaire]`, `[Score Conformité]`, `[Nb Anomalies Critiques]`, `[Anomalies Ouvertes +90 j]` |
| Gauche | Matrice règles × gravité | Lignes `DQ_RULE[nom]` · colonnes `DQ_RULE[gravite_libelle]` · valeur `[Nb Anomalies]` · mise en forme *Échelle de couleurs* blanc → rouge |
| Centre | Graphique à barres | **Cohérence nationalité / résidence / document** : règles `KYC_NAT_RES_VIDE`, `KYC_NAT_DOC`, `KYC_RES_DOC`, `KYC_RES_STATUT` · axe `DQ_RULE[nom]` · valeur `[Taux Conformité]` · ligne de référence = `[Seuil Règle]` |
| Droite | Graphique à barres | **Validité des pièces** : `KYC_PIECE_VIDE`, `KYC_CIN_FORMAT`, `KYC_PASSEPORT_FORMAT`, `KYC_MF_FORMAT`, `KYC_PIECE_EXPIREE`, `KYC_EXPIRATION_VIDE` |
| Bas | Tableau | **Profil de risque** : `KYC_REVUE_ECHUE`, `KYC_RISQUE_VIDE`, `KYC_PEP_RISQUE`, `KYC_FATCA_VIDE`, `KYC_FATCA_INDICE_US`, `KYC_PROFESSION_VIDE` avec `[Nb Anomalies]`, `[Évolution Anomalies]`, `[Âge Moyen Anomalies Ouvertes (j)]` |

Lecture : `KYC_PEP_RISQUE` (PEP non classé à risque élevé) et `KYC_PIECE_EXPIREE` sont critiques : toute anomalie
ouverte doit être traitée en priorité. Le bloc *Cohérence* correspond aux contrôles croisés nationalité / pays de
résidence / type de pièce / statut de résident.

### 4.4 Contacts

**Question** : peut-on joindre les clients (téléphone, email, adresse) ?

Filtre de page : `DQ_RULE[domaine]` = **Contacts** (10 règles `CTC_*`).

| Zone | Visuel | Champs |
|---|---|---|
| KPI | Cartes | `[Score Contacts]`, `[Score Complétude]`, `[Score Validité]`, `[Nb Corrections Automatisables]` |
| Gauche | Graphique à barres empilées 100 % | Axe `DQ_RULE[nom]` · valeurs `[Nb Conformes]`, `[Nb Anomalies]` (vert / rouge) |
| Centre haut | Anneau | Corrections proposées par `DQ_CORRECTION[type_correction]` (`NORMALISATION_TEL`, `NORMALISATION_EMAIL`…) · valeur `[Nb Corrections Proposées]` |
| Centre bas | Carte | `[% Corrections Automatisables]` |
| Droite | Tableau d'exemples | `DQ_DETAIL[client_id]`, `DQ_RULE[nom]`, `DQ_DETAIL[valeur]` · filtre visuel `[Filtre Détail Snapshot Courant]` = 1 · filtre `rule_id` dans (`CTC_TEL_FORMAT`, `CTC_EMAIL_FORMAT`, `CTC_EMAIL_JETABLE`, `CTC_TEL_FICTIF`) |

Lecture : les formats téléphone (`+216` suivi de 8 chiffres) et email sont en grande partie **corrigeables
automatiquement** (normalisation) ; les numéros fictifs (`CTC_TEL_FICTIF`) et partagés (`CTC_TEL_PARTAGE`) demandent un
contact client.

### 4.5 Segmentation

**Question** : la qualité diffère-t-elle selon le type de client et le segment commercial ?

| Zone | Visuel | Champs |
|---|---|---|
| KPI | Cartes | `[Score DQ]` pour PP et PM (deux cartes avec filtre visuel `DIM_SEGMENT[type_client]`), `[Anomalies par Client Concerné]` |
| Gauche | Matrice | Lignes `DIM_SEGMENT[libelle_type]` > `DIM_SEGMENT[segment]` · colonnes `DQ_RULE[domaine]` · valeur `[Score DQ]` · couleur de fond `[Couleur Score]` |
| Droite haut | Histogramme groupé | Axe `DIM_SEGMENT[segment]` · valeurs `[% Clients Conformes]`, `[% Clients Anomalie Critique]` |
| Droite bas | Nuage de points | Détails `DIM_SEGMENT[segment]` · X `[Nb Clients]` · Y `[Score DQ]` · taille `[Nb Anomalies]` |

Note : les règles propres aux personnes morales (`ID_RS_VIDE`, `KYC_MF_FORMAT`) ou physiques (`ID_PRENOM_VIDE`,
`ID_SEXE_CIVILITE`…) ne portent que sur leur population. Le taux se calcule donc sur les **clients concernés**, ce qui
rend les segments comparables.

### 4.6 Évolution

**Question** : la qualité s'améliore-t-elle, et les corrections suivent-elles le flux de nouvelles anomalies ?

Sur cette page, **ne synchronisez pas** le segment de mois : les visuels ont `DIM_SNAPSHOT[libelle_mois]` en axe.

| Zone | Visuel | Champs |
|---|---|---|
| KPI | Cartes | `[Progression Depuis Origine (pts)]`, `[Taux de Correction]`, `[Délai Moyen de Correction (j)]`, `[Âge Moyen Anomalies Ouvertes (j)]` |
| Haut gauche | Courbes | Axe mois · `[Score Identité]`, `[Score Réglementaire]`, `[Score Contacts]`, `[Objectif Score]` |
| Haut droite | Histogramme groupé et courbe | Axe mois · colonnes `[Nouvelles Anomalies (période)]`, `[Anomalies Corrigées (période)]` · courbe `[Anomalies Ouvertes]` |
| Bas gauche | Graphique en aires empilées | Axe mois · légende `DQ_RULE[dimension]` · valeur `[Nb Anomalies]` |
| Bas droite | Matrice | Lignes `DQ_RULE[nom]` · colonnes `DIM_SNAPSHOT[libelle_mois]` · valeur `[Taux Conformité]` · couleur de fond `[Couleur Taux Règle]` (carte de chaleur des tendances) |

Lecture : un écart durable entre *nouvelles* et *corrigées* signale un problème à la source (saisie en agence) plutôt
qu'un retard de traitement.

### 4.7 Agences

**Question** : quelles agences concentrent les anomalies, et lesquelles progressent ?

| Zone | Visuel | Champs |
|---|---|---|
| KPI | Cartes | `[Nb Agences Sous Seuil]`, `[Agence Meilleur Score]`, `[Agence Score le Plus Faible]`, `[Seuil Agence]` |
| Gauche | Carte (Azure Maps) | Latitude / longitude de `REF_AGENCE` · taille `[Nb Anomalies]` · couleur des bulles `[Couleur Score]` · info-bulle `[Score DQ]`, `[Rang Agence]` |
| Droite haut | Tableau de classement | `[Rang Agence]`, `REF_AGENCE[agence_nom]`, `REF_AGENCE[region]`, `[Score DQ]`, `[Évolution Score (pts)]`, `[% Clients Conformes]`, `[Nb Anomalies Critiques]` · tri par rang · icônes sur `[Évolution Score (pts)]` (flèches) |
| Droite bas | Courbes | Axe mois · valeur `[Score DQ]` · légende `REF_AGENCE[agence_nom]` · filtre *N premiers* / segment pour comparer 3–4 agences |

Points à faire ressortir dans les données simulées : la **campagne de remédiation de Kairouan** (avril–juin 2026, forte
progression) et la **dégradation de Gafsa**. Un signet par cas (*Affichage > Signets*) facilite la présentation.

> Si l'option *Azure Maps* est désactivée par l'administrateur, utilisez une carte remplie par `REF_AGENCE[gouvernorat]`
> ou un histogramme par `region`.

### 4.8 Alertes

**Question** : quelles alertes demandent une action au dernier snapshot ?

| Zone | Visuel | Champs |
|---|---|---|
| KPI | Cartes | `[Nb Alertes]`, `[Nb Alertes Critiques]`, `[Nb Alertes Majeures]`, `[Anomalies Ouvertes +90 j]` |
| Gauche | Anneau | Légende `DQ_ALERT[type_alerte]` · valeur `[Nb Alertes]` |
| Centre | Tableau des alertes | `DQ_ALERT[niveau]`, `[type_alerte]`, `DQ_RULE[nom]`, `REF_AGENCE[agence_nom]`, `[valeur]`, `[seuil]`, `[valeur_precedente]`, `[message]` · filtre visuel `[Filtre Alerte Snapshot Courant]` = 1 · couleur de fond de `niveau` par `[Couleur Niveau Alerte]` · tri par `niveau` |
| Bas | Histogramme empilé | Axe mois · légende `DQ_ALERT[niveau]` · valeur `[Nb Alertes]` (historique des alertes, segment de mois non synchronisé sur ce visuel : *Modifier les interactions* → *Aucun*) |

Rappel des déclencheurs (paramétrés dans `config.yaml`) :

| Type | Déclencheur |
|---|---|
| `SEUIL_GLOBAL` | Score DQ global < 98,5 % |
| `SEUIL_REGLE` | Taux d'une règle < seuil de sa gravité (98 / 97 / 95 / 90 %) |
| `DEGRADATION_REGLE` | Baisse > 0,5 pt vs snapshot précédent |
| `SEUIL_AGENCE` | Score d'une agence < 97 % (critique < 94 %) |
| `ANCIENNETE` | Anomalies critiques ouvertes depuis plus de 90 jours |

Option : une alerte Power BI Service sur la carte `[Nb Alertes Critiques]` (*Gérer les alertes*, seuil > 0) envoie un
email après chaque actualisation.

### 4.9 Détail (drill-through)

**Usage** : depuis n'importe quel visuel portant une règle, une agence ou un segment, clic droit > *Extraire* > *Détail*
pour obtenir la liste des fiches à corriger.

1. Nouvelle page `Détail`, *Type de page* : **Extraire**.
2. Champs d'extraction : `DQ_RULE[nom]`, `REF_AGENCE[agence_nom]`, `DIM_SEGMENT[segment]` ; *Conserver tous les
   filtres* activé. Un bouton *Retour* est ajouté automatiquement.
3. Visuels :

| Zone | Visuel | Champs |
|---|---|---|
| Haut | Cartes | `[Nb Anomalies (détail)]`, `[Âge Moyen Anomalies Ouvertes (j)]` |
| Centre | Tableau | `DQ_DETAIL[client_id]`, `REF_AGENCE[agence_nom]`, `DIM_SEGMENT[segment]`, `DQ_RULE[nom]`, `DQ_RULE[gravite_libelle]`, `DQ_DETAIL[champ]`, `DQ_DETAIL[valeur]`, `DQ_DETAIL[date_premiere_detection]`, `DQ_DETAIL[anciennete_jours]` · filtre `[Filtre Détail Snapshot Courant]` = 1 · tri décroissant par ancienneté · barres de données sur `anciennete_jours` |
| Bas | Tableau | Correction proposée : `DQ_CORRECTION[client_id]`, `[champ]`, `[valeur_actuelle]`, `[valeur_proposee]`, `[type_correction]`, `[auto_applicable]` |

Le tableau central s'exporte en Excel (*Plus d'options > Exporter les données*) pour transmission aux agences.

---

## 5. Contrôle de cohérence

Avec les données simulées (`simulate_history.py --clients 20000 --end 2026-12-10 --months 13`), au dernier snapshot (10/12/2026), sans
filtre, les valeurs attendues sont :

| Mesure | Valeur attendue | Source de contrôle |
|---|---|---|
| `[Score DQ]` | 98,86 % | `DQ_RUN_LOG.score_dq` |
| `[Nb Anomalies]` | 6 505 | `DQ_RUN_LOG.nb_anomalies` |
| `[Nb Clients]` | 20 168 | `DQ_RUN_LOG.nb_clients` |
| `[Nb Clients avec Anomalie]` | 5 316 | `DQ_SNAPSHOT_CLIENT` |
| `[% Clients Conformes]` | 73,6 % | (20 168 − 5 316) / 20 168 |
| `[Nb Clients Anomalie Critique]` | 503 | `DQ_SNAPSHOT_CLIENT` |
| `[Nb Alertes]` | 10 (6 critiques, 4 majeures) | `DQ_ALERT` |
| `[Nb Corrections Proposées]` | 12 554 | `DQ_RUN_LOG.message` |
| `[Nb Doublons à Fusionner]` | 168 | `DQ_CORRECTION` |
| `[Nb Règles Contrôlées]` | 35 | `DQ_RULE` |

Les requêtes de `sql/requetes_controle.sql` recalculent ces indicateurs directement en base. Un écart signale en général
une relation manquante ou un type de colonne mal détecté (date importée en texte).

Si les données sont régénérées, ces valeurs changent : prenez comme référence la dernière ligne de `DQ_RUN_LOG`.

---

## 6. Publication et actualisation

1. *Accueil > Publier* vers l'espace de travail de l'équipe Data Governance.
2. Pour la source SQL Server : configurer la **passerelle de données locale**, puis une actualisation planifiée à
   **07:00**, après le run du moteur à 06:00 (`scripts/run_dq.bat`, voir `docs/conception.md` § 8).
3. Sécurité au niveau des lignes (optionnel) : rôle `Agence` sur `REF_AGENCE` avec le filtre
   `[agence_code] = LOOKUPVALUE(...)` à partir d'une table d'habilitations, pour que chaque directeur d'agence ne voie que
   son périmètre.
4. Créer une **application** Power BI avec les pages dans l'ordre : Executive Summary, Identité, Réglementaire,
   Contacts, Segmentation, Évolution, Agences, Alertes (la page Détail est masquée et accessible par extraction).
