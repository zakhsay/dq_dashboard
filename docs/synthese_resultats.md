# Synthèse des résultats — Qualité du référentiel client

> **Données simulées.** Les résultats ci-dessous portent sur un référentiel fictif d'environ 20 000 clients répartis
> dans 15 agences, généré par `scripts/simulate_history.py`, avec des anomalies injectées et deux scénarios
> volontaires : une campagne de remédiation à Kairouan et une dégradation de la saisie à Gafsa. Ils illustrent ce que le
> tableau de bord permet de lire ; ils ne décrivent pas une banque réelle.

Période analysée : 13 snapshots, du 31/12/2025 au 10/12/2026 (12 fins de mois, puis le snapshot du jour).
Chaque figure correspond à une page du tableau de bord Power BI ; elles sont régénérées après chaque run par
`python scripts/figures_synthese.py` (chiffres sources : `docs/figures/chiffres_cles.json`).

## Résumé

| Indicateur | Déc. 2025 | 10 déc. 2026 | Lecture |
|---|---|---|---|
| Score DQ pondéré | 97,91 % | **98,86 %** | +0,95 pt ; objectif de 98,5 % atteint fin juillet 2026 |
| Anomalies détectées | 11 611 | **6 505** | −44 % |
| Clients sans aucune anomalie | — | **73,6 %** | 5 316 clients concernés par au moins une anomalie, dont 503 par une anomalie critique |
| Règles sous leur seuil | — | **5 / 35** | toutes dans le domaine réglementaire |
| Agences sous le seuil de 97 % | — | **1 / 15** | Gafsa (95,99 %) |
| Alertes | 13 | **10** | 6 critiques, 4 majeures |

**Trois messages pour la direction**

1. La qualité progresse régulièrement et dépasse l'objectif depuis l'été ; la progression ralentit depuis novembre
   (98,86 % au 30/11 comme au 10/12).
2. Le risque se concentre sur la **conformité réglementaire** (score 96,0 %, contre 98,9 % à 99,3 % pour les autres
   dimensions) : pièces d'identité expirées, PEP non classés à risque élevé, indices d'américanité non documentés.
3. **Gafsa** décroche : c'est la seule agence sous le seuil, et ses nouveaux clients arrivent avec environ cinq fois plus
   d'anomalies que dans le reste du réseau.

---

## 1. Executive Summary

![Score DQ pondéré par snapshot](figures/01_executive_score.png)

Le score pondéré passe de 97,91 % à 98,86 %. La pente s'accentue entre mars et juin 2026, sous l'effet de la campagne
de Kairouan (§ 7), et l'objectif de 98,5 % est franchi fin juillet. Le point du 10/12 ne couvre que 10 jours après le
snapshot de fin novembre : la stabilité observée n'est pas encore un signal de plateau.

![Score DQ par dimension](figures/02_executive_dimensions.png)

Quatre dimensions sur cinq dépassent l'objectif. La **conformité** (96,0 %) reste nettement en dessous : ce sont les
règles réglementaires, à poids élevé, qui tirent le score global vers le bas.

## 2. Identité

![Règles du domaine Identité](figures/03_identite_regles.png)

Les 9 règles d'identité respectent leur seuil. Les volumes les plus élevés concernent les **doublons** : 198 doublons
probables (identité similaire) et 138 doublons sur pièce d'identité, qui donnent 168 propositions de fusion à valider.
Les doublons probables reposent sur une similarité de noms : ce sont des présomptions, à confirmer avant fusion.

## 3. Réglementaire

![Règles du domaine Réglementaire](figures/04_reglementaire_regles.png)

C'est le domaine prioritaire : **5 des 16 règles sont sous leur seuil**.

| Règle | Conformité | Seuil | Commentaire |
|---|---|---|---|
| Indice US non documenté | 50,5 % | 97 % | Une fiche sur deux présentant un indice d'américanité (nationalité, résidence ou téléphone américains) n'est pas déclarée `US_PERSON` ; faible volume (139) mais exposition réglementaire directe |
| Pièce d'identité expirée | 90,6 % | 98 % | 202 clients, dont 143 depuis plus de 90 jours (alerte d'ancienneté) |
| PEP sans risque élevé | 94,1 % | 98 % | 13 clients seulement, mais gravité critique (obligation LCB-FT) |
| Étranger résident sans carte de séjour | 94,7 % | 97 % | Contrôle de cohérence nationalité / résidence / pièce |
| Format matricule fiscal invalide | 96,9 % | 97 % | Juste sous le seuil ; corrigeable par contrôle de saisie |

Les plus gros volumes (profession non renseignée : 633, revue KYC échue : 602, statut FATCA vide : 443) restent au-dessus
de leur seuil, mais forment l'essentiel du stock à traiter en agence.

## 4. Contacts

![Règles du domaine Contacts](figures/05_contacts_regles.png)

Toutes les règles de contact respectent leur seuil. L'**email non renseigné** (1 218 clients, 94,0 %) est le premier
poste d'anomalies du référentiel tous domaines confondus.

![Propositions de nettoyage](figures/05_contacts_corrections.png)

Le moteur propose 12 554 corrections, dont **96,5 % sont automatisables** (12 114) : il s'agit surtout de normaliser les
numéros de téléphone au format `+216XXXXXXXX` (9 717), les noms (1 206) et les emails (1 191). Ces normalisations ne
changent pas le sens de la donnée ; elles peuvent être appliquées par `python -m dq_engine apply-corrections --execute`
après validation. Les 440 autres (fusions de doublons, civilité ou statut de résidence déduits) demandent une
vérification humaine.

## 5. Segmentation

![Qualité par segment](figures/06_segmentation.png)

Le score pondéré est homogène entre segments (98,8 % à 99,0 %). Les **personnes morales** ont davantage de clients
entièrement conformes (PME 79,5 %, Grandes Entreprises 78,0 %) que les personnes physiques (71,6 % à 73,9 %), en partie
parce que les fiches de personnes physiques sont soumises à plus de règles (prénom, civilité, date de naissance,
profession) : chaque règle supplémentaire est une occasion de plus d'avoir au moins une anomalie. Le segment
**Professionnel** est le moins bon (71,6 % de clients conformes).

## 6. Évolution

![Flux et stock d'anomalies](figures/07_evolution_flux.png)

Chaque mois, les corrections dépassent nettement les nouvelles anomalies : 6 643 corrections contre 1 537 nouvelles
anomalies sur l'année. Le stock d'anomalies ouvertes baisse donc de 11 611 à 6 505. Le pic d'avril à juin correspond à
la campagne de Kairouan. Le délai moyen de correction reste long (**179 jours**) : la plupart des anomalies sont
corrigées à l'occasion d'une revue KYC ou d'une visite du client, et non de façon proactive.

Le dernier intervalle (30/11 → 10/12) ne couvre que 10 jours ; ses volumes ne sont pas comparables à ceux d'un mois
complet.

## 7. Agences : Kairouan et Gafsa

![Kairouan et Gafsa comparées au réseau](figures/08_agences_kairouan_gafsa.png)

**Kairouan : effet d'une campagne de remédiation.** L'agence était avant-dernière du réseau fin mars (95,97 %, rang 14
sur 15). Pendant la campagne d'avril à juin 2026, **821 des 946 anomalies ouvertes au 31 mars ont été corrigées** (87 %)
et le score est passé à 99,35 % fin juin, soit +3,4 points en un trimestre. Le gain s'est maintenu ensuite (99,18 % au
10/12, 3e rang). C'est la preuve qu'une action ciblée, pilotée par la liste de détail du tableau de bord, produit un
effet mesurable et durable.

**Gafsa : décrochage par la saisie des nouveaux clients.** Le score de Gafsa stagne autour de 96 % (95,90 % → 95,99 %)
pendant que celui du réseau progresse. L'écart passe de 2,0 à 2,9 points. Gafsa est la seule agence sous le seuil de
97 %, avec une alerte `SEUIL_AGENCE` permanente. La cause apparaît dans le registre des anomalies : chaque nouveau client
ouvert à Gafsa génère en moyenne **4,0 anomalies**, contre 0,85 dans le reste du réseau. Les corrections du stock sont
annulées par la mauvaise qualité de la saisie à l'entrée en relation. La réponse doit donc porter sur la saisie
(formation, contrôles bloquants dans l'outil d'ouverture de compte), et non sur une campagne de correction.

![Classement des agences](figures/09_agences_classement.png)

Hors Gafsa, toutes les agences sont au-dessus de 98 %. Les agences du Grand Tunis occupent le haut du classement ;
Sakiet Ezzit et Gabès ferment la marche, au-dessus du seuil.

## 8. Alertes

![Alertes par snapshot](figures/10_alertes.png)

Le nombre d'alertes baisse de 13 à 10. Les alertes **critiques** passent de 3 à 7 en avril et restent ensuite à 6. Cette
hausse n'est pas une dégradation : elle vient des alertes d'**ancienneté**, qui se déclenchent lorsque des anomalies
critiques restent ouvertes plus de 90 jours, ce qui devient possible trois mois après le début de l'historique.

Alertes ouvertes au 10/12/2026 :

| Niveau | Alerte |
|---|---|
| Critique | Pièce d'identité expirée : conformité 90,64 % < seuil 98 % |
| Critique | PEP sans risque élevé : conformité 94,06 % < seuil 98 % |
| Critique | Pièce d'identité expirée : 143 anomalies ouvertes depuis plus de 90 jours |
| Critique | Pièce d'identité non renseignée : 132 anomalies ouvertes depuis plus de 90 jours |
| Critique | Doublon sur pièce d'identité : 82 anomalies ouvertes depuis plus de 90 jours |
| Critique | PEP sans risque élevé : 12 anomalies ouvertes depuis plus de 90 jours |
| Majeure | Indice US non documenté : conformité 50,53 % < seuil 97 % |
| Majeure | Étranger résident sans carte de séjour : conformité 94,73 % < seuil 97 % |
| Majeure | Format matricule fiscal invalide : conformité 96,88 % < seuil 97 % |
| Majeure | Agence de Gafsa : score DQ 95,99 % < seuil 97 % |

## Recommandations

| Priorité | Action | Indicateur de suivi |
|---|---|---|
| 1 | Traiter les 13 PEP non classés à risque élevé et les 202 pièces expirées (relance clients, blocage des opérations selon la politique LCB-FT) | Alertes critiques → 0 |
| 2 | Documenter les 139 indices US (auto-certification FATCA) | Conformité `KYC_FATCA_INDICE_US` ≥ 97 % |
| 3 | Appliquer les 12 114 corrections automatisables après validation par la Data Governance | Score Contacts, Score Validité |
| 4 | Gafsa : formation à la saisie et contrôles bloquants à l'ouverture de compte, plutôt qu'une campagne de correction | Nouvelles anomalies par nouveau client ≤ 1 |
| 5 | Généraliser le modèle de Kairouan aux agences en bas du classement (Sakiet Ezzit, Gabès) | Score agence, rang |
| 6 | Valider puis fusionner les 168 doublons proposés | `ID_DOUBLON_PIECE`, `ID_DOUBLON_PROBABLE` |
