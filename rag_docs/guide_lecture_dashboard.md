---
titre: Guide de lecture du tableau de bord Data Quality
domaine: Transverse
version: 1.1
date: 2026-12-01
---

# Guide de lecture du tableau de bord Data Quality

Le tableau de bord Power BI « Data Quality Référentiel client » présente la qualité du référentiel client mesurée par le moteur DQ. Il comporte 8 pages d'analyse et une page de détail. Les données sont actualisées chaque jour à 07:00.

## Principes de lecture communs

- Sans sélection, toutes les pages présentent le dernier snapshot. Le segment de mois, en haut de chaque page, permet de revenir à une situation passée.
- Les filtres Agence, Segment, Type de client et Gravité s'appliquent à toutes les pages.
- Code couleur : vert lorsque l'objectif est atteint (score supérieur ou égal à 98,5 %, règle au-dessus de son seuil), ambre en zone de vigilance (score entre 97 % et 98,5 %), rouge sous le seuil.
- Les évolutions sont exprimées en points de pourcentage (pts) par rapport au snapshot précédent.

## Page 1 : Executive Summary

Public : direction et Comité de gouvernance. Question : la qualité du référentiel est-elle au niveau attendu et dans quel sens évolue-t-elle ?

- Score DQ : score pondéré de la banque, comparé à l'objectif de 98,5 % (jauge) et au snapshot précédent.
- % clients conformes : part des clients sans aucune anomalie.
- Nb anomalies et son évolution en pourcentage.
- Nb alertes critiques : doit être égal à zéro.
- Score par dimension de qualité, courbe d'évolution du score et top 5 des règles en nombre d'anomalies.

## Page 2 : Identité

Question : les données d'identification sont-elles complètes, valides et uniques ? Elle porte sur les 9 règles ID_*.

- Tableau des règles avec leur taux de conformité, leur seuil et leur statut (conforme ou sous seuil).
- Répartition des anomalies entre personnes physiques et morales.
- Focus doublons : nombre de doublons sur pièce et de doublons probables, liste des fusions proposées (Nb Doublons à Fusionner).

## Page 3 : Réglementaire

Question : le référentiel respecte-t-il les obligations KYC, LBC/FT et FATCA ? Elle porte sur les 16 règles KYC_*.

- Score Réglementaire et Score Conformité.
- Matrice des anomalies par règle et par gravité.
- Bloc cohérence nationalité, résidence et pièce (règles KYC_NAT_RES_VIDE, KYC_NAT_DOC, KYC_RES_DOC, KYC_RES_STATUT).
- Bloc validité des pièces et bloc profil de risque (revue KYC, niveau de risque, PEP, FATCA, profession).
- Anomalies ouvertes depuis plus de 90 jours.

## Page 4 : Contacts

Question : peut-on joindre les clients ? Elle porte sur les 10 règles CTC_*.

- Score Contacts, Score Complétude et Score Validité.
- Part des contrôles conformes et en anomalie pour chaque règle.
- Corrections proposées par type et part des corrections automatisables (% Corrections Automatisables).

## Page 5 : Segmentation

Question : la qualité diffère-t-elle selon le type de client (personne physique, personne morale) et le segment commercial (Particulier, Premium, Professionnel, PME, Grande Entreprise) ?

- Score DQ par segment et par domaine.
- % clients conformes et % clients avec une anomalie critique par segment.
- Le taux de conformité étant calculé sur la population concernée par chaque règle, les segments sont comparables entre eux.

## Page 6 : Évolution

Question : la qualité s'améliore-t-elle et les corrections suivent-elles le flux de nouvelles anomalies ?

- Progression depuis l'origine (en points), taux de correction, délai moyen de correction et âge moyen des anomalies ouvertes.
- Scores par domaine mois par mois.
- Nouvelles anomalies et anomalies corrigées par période, stock d'anomalies ouvertes.
- Carte de chaleur des taux de conformité par règle et par mois.
- Un écart durable entre nouvelles anomalies et anomalies corrigées signale un problème de saisie à la source plutôt qu'un retard de traitement.

## Page 7 : Agences

Question : quelles agences concentrent les anomalies et lesquelles progressent ?

- Nombre d'agences sous le seuil de 97 %, agence au meilleur score et agence au score le plus faible.
- Carte des agences : taille des bulles selon le nombre d'anomalies, couleur selon le score.
- Classement des agences par score DQ (Rang Agence), avec l'évolution du score et le pourcentage de clients conformes.
- Courbes d'évolution pour comparer quelques agences.

## Page 8 : Alertes

Question : quelles alertes demandent une action au dernier snapshot ?

- Nombre d'alertes, d'alertes critiques et d'alertes majeures.
- Répartition par type d'alerte (SEUIL_GLOBAL, SEUIL_REGLE, DEGRADATION_REGLE, SEUIL_AGENCE, ANCIENNETE).
- Tableau des alertes du dernier snapshot avec la valeur observée, le seuil et la valeur précédente.
- Historique des alertes par mois.

## Page Détail

Accessible par clic droit, puis Extraire, depuis une règle, une agence ou un segment. Elle liste les anomalies ligne à ligne (client, champ, valeur incriminée, ancienneté) et les corrections proposées. Cette page est réservée aux équipes habilitées : elle contient des données client individuelles. Elle peut être exportée vers Excel pour transmission aux agences.

## Indicateurs clés et leur définition

| Indicateur | Définition |
|---|---|
| Score DQ | Score pondéré : somme des poids × contrôles conformes / somme des poids × contrôles |
| Taux Conformité | (contrôles − anomalies) / contrôles |
| % Clients Conformes | Clients sans anomalie / clients contrôlés |
| Évolution Score (pts) | Score du snapshot − score du snapshot précédent |
| Taux de Correction | Corrigées / (corrigées + ouvertes) |
| Délai Moyen de Correction (j) | Moyenne de (date de correction − date de première détection) |
| Anomalies Ouvertes +90 j | Anomalies non corrigées détectées pour la première fois il y a plus de 90 jours |
| Rang Agence | Classement des agences par score DQ décroissant |
