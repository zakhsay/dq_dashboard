---
titre: Glossaire Data Quality
domaine: Transverse
version: 1.0
date: 2026-09-01
---

# Glossaire Data Quality

Définitions des termes utilisés dans le tableau de bord Data Quality, les procédures de remédiation et la politique de gouvernance des données.

## Dimensions de qualité

- Complétude : la donnée obligatoire est renseignée (exemples : nom, pièce d'identité, profession, adresse).
- Validité : la donnée respecte son format ou son domaine de valeurs (exemples : CIN sur 8 chiffres, téléphone +216, email).
- Unicité : l'entité est représentée une seule fois dans le référentiel (exemples : doublon de pièce, doublon probable, téléphone partagé).
- Cohérence : les données sont cohérentes entre elles (exemples : nationalité et type de pièce, pays et statut de résidence, sexe et civilité).
- Conformité : la donnée respecte une obligation réglementaire (exemples : pièce expirée, revue KYC échue, PEP non classé à risque élevé).

## Indicateurs

- Contrôle : application d'une règle à un client de sa population contrôlée. Le nombre de contrôles d'une règle est la taille de sa population.
- Population contrôlée : ensemble des clients concernés par une règle. Par exemple, la règle sur le format du passeport ne porte que sur les clients ayant un passeport.
- Anomalie : contrôle en échec, c'est-à-dire un client de la population qui ne respecte pas la règle.
- Taux de conformité : (contrôles − anomalies) / contrôles, calculé pour une règle ou un groupe de règles.
- Score DQ pondéré : somme des poids × contrôles conformes, divisée par la somme des poids × contrôles. Le poids dépend de la gravité de la règle (Critique 5, Haute 3, Moyenne 2, Basse 1) : une anomalie critique pèse cinq fois plus qu'une anomalie basse.
- Objectif de score : 98,5 % pour la banque. Le seuil d'une agence est de 97 %.
- Pourcentage de clients conformes : part des clients contrôlés qui n'ont aucune anomalie.
- Taux de correction : anomalies corrigées / (anomalies corrigées + anomalies ouvertes).
- Délai moyen de correction : moyenne, en jours, de l'écart entre la première détection et la correction d'une anomalie.
- Ancienneté d'une anomalie : nombre de jours écoulés depuis sa première détection.

## Gravité et seuil

- Gravité : niveau d'impact d'une règle (Critique, Haute, Moyenne, Basse).
- Seuil de conformité : taux de conformité minimal attendu pour une règle selon sa gravité : 98 % (Critique), 97 % (Haute), 95 % (Moyenne), 90 % (Basse).

## Objets techniques

- Snapshot : photographie de la qualité du référentiel à une date donnée. Le moteur produit un snapshot à chaque exécution ; relancer le moteur pour la même date remplace le snapshot sans créer de doublon.
- DQ_SNAPSHOT : table des résultats agrégés par date, règle, agence et segment (nombre de contrôles et d'anomalies). Elle sert au calcul des scores et des tendances.
- DQ_DETAIL : table des anomalies ligne à ligne (client, champ, valeur incriminée, ancienneté). Elle sert aux listes de correction.
- DQ_ANOMALY : registre du cycle de vie des anomalies. Statuts : OUVERTE (anomalie présente au dernier snapshot) et CORRIGEE (anomalie disparue, avec la date de correction). Une anomalie qui réapparaît est rouverte.
- DQ_ALERT : alertes générées à chaque snapshot.
- DQ_CORRECTION : propositions de nettoyage du dernier run (normalisations automatisables, corrections à valider, fusions de doublons).
- Moteur DQ : programme Python qui exécute les règles chaque jour à 06:00 et alimente les tables DQ ; il ne modifie jamais le référentiel client sans commande explicite.

## Types d'alertes

- SEUIL_GLOBAL : score DQ de la banque inférieur à l'objectif de 98,5 % (niveau Critique).
- SEUIL_REGLE : taux de conformité d'une règle inférieur au seuil de sa gravité.
- DEGRADATION_REGLE : baisse du taux de conformité d'une règle de plus de 0,5 point par rapport au snapshot précédent (niveau Majeure).
- SEUIL_AGENCE : score DQ d'une agence inférieur à 97 % (niveau Majeure, Critique en dessous de 94 %).
- ANCIENNETE : anomalies critiques ouvertes depuis plus de 90 jours (niveau Critique).

## Réglementation et métier

- KYC (Know Your Customer) : ensemble des obligations d'identification et de connaissance du client.
- LBC/FT : lutte contre le blanchiment de capitaux et le financement du terrorisme.
- PEP (personne politiquement exposée) : personne qui exerce ou a exercé une fonction publique importante ; elle relève de mesures de vigilance renforcée et doit être classée en risque ELEVE.
- FATCA : réglementation américaine imposant l'identification des contribuables américains (US_PERSON) ; un indice d'américanité doit être documenté.
- CIN : carte d'identité nationale tunisienne (8 chiffres).
- Personne physique (PP) / personne morale (PM) : type de client. Les segments PP sont Particulier, Premium et Professionnel ; les segments PM sont PME et Grande Entreprise.
- Data Owner : direction propriétaire d'un domaine de données, responsable de sa qualité.
- Data Steward : référent opérationnel qui suit la qualité d'un domaine et coordonne la remédiation.
