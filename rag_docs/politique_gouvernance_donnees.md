---
titre: Politique de gouvernance des données référentielles clients
domaine: Transverse
version: 1.4
date: 2026-06-30
---

# Politique de gouvernance des données référentielles clients

Cette politique fixe l'organisation, les responsabilités et les règles de pilotage de la qualité des données du référentiel client de la banque. Elle est approuvée par le Comité de gouvernance des données et revue chaque année.

## Principes

1. La donnée client est un actif de la banque : chaque domaine de données a un propriétaire identifié.
2. La qualité est mesurée de façon continue, par des règles écrites, versionnées et publiées dans le catalogue des règles.
3. Une anomalie est corrigée à la source, dans le système cœur bancaire, et jamais dans une copie ou un rapport.
4. Les données personnelles des clients ne sortent pas du système d'information de la banque. Les outils d'analyse, y compris l'assistant Data Quality, fonctionnent sur des serveurs internes, sans appel à un service cloud externe.
5. Tout traitement de données clients respecte le principe du besoin d'en connaître.

## Organisation et rôles

| Rôle | Titulaire | Responsabilités |
|---|---|---|
| Comité de gouvernance des données | Présidé par le Directeur Général Adjoint, avec les Data Owners, la Conformité, la DSI et l'Audit | Se réunit chaque mois ; valide les règles et les seuils, arbitre les priorités, suit le score DQ |
| Data Owner Réglementaire | Direction Conformité | Données KYC, LBC/FT et FATCA |
| Data Owner Identité et Contacts | Direction du Réseau | Données d'identité et de contact saisies en agence |
| Data Stewards | Un référent par domaine (KYC, Identité, Contacts) | Suivi du tableau de bord, relance des agences, validation des corrections |
| Back-office Référentiel | Direction des Opérations | Saisie des corrections et des fusions dans le système cœur bancaire |
| Équipe Data Quality | Direction de la Data | Maintenance du moteur DQ, des règles et du tableau de bord |

## Objectifs

- Score DQ pondéré de la banque supérieur ou égal à 98,5 %.
- Score DQ de chaque agence supérieur ou égal à 97 %.
- Aucune anomalie critique ouverte depuis plus de 90 jours.
- Chaque règle au-dessus de son seuil de conformité : 98 % (Critique), 97 % (Haute), 95 % (Moyenne), 90 % (Basse).

## Cycle de pilotage

1. Chaque jour à 06:00, le moteur DQ exécute les 35 règles et produit un snapshot ; le tableau de bord Power BI est actualisé à 07:00.
2. Chaque semaine, les Data Stewards relancent les agences sur les anomalies critiques et sur les alertes ouvertes.
3. Chaque mois, le Comité de gouvernance examine le score global, les règles sous leur seuil, le classement des agences et les alertes critiques, et décide des actions (campagne de remédiation, formation, évolution d'un contrôle de saisie).
4. Une agence sous le seuil de 97 % pendant deux mois consécutifs fait l'objet d'un plan d'action présenté par son directeur au Comité.

## Gestion des règles

- Toute création, modification ou désactivation de règle est demandée par un Data Owner et validée par le Comité de gouvernance.
- Une règle est décrite par son identifiant, son libellé, sa dimension, son domaine, sa gravité, le champ contrôlé et la population contrôlée.
- Une nouvelle règle est d'abord exécutée pendant un mois sans alerte, pour calibrer son seuil.

## Corrections automatiques

Seules les normalisations sans changement de sens (format du téléphone, casse et espaces de l'email, casse du nom) peuvent être appliquées automatiquement, après validation du lot par le Data Steward concerné. Les déductions (civilité, statut de résidence) et les fusions de doublons sont toujours validées par un humain.

## Usage de l'intelligence artificielle

L'assistant Data Quality est un outil d'aide à la lecture des indicateurs et des procédures. Il fonctionne avec un modèle de langage hébergé en interne et n'accède qu'à des vues agrégées par agence et par règle : il n'a accès à aucune donnée client individuelle et doit refuser toute demande portant sur un client nommé ou identifié. Ses réponses ne remplacent pas une décision de la Conformité. Chaque échange est journalisé pour audit (table DQ_LLM_LOG).

## Conservation

- Les snapshots agrégés (DQ_SNAPSHOT) sont conservés 5 ans pour le suivi des tendances.
- Le détail des anomalies (DQ_DETAIL) est conservé 13 mois, puis purgé.
- Le journal de l'assistant (DQ_LLM_LOG) est conservé 12 mois.
