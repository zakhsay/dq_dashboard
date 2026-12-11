---
titre: Procédure de traitement des doublons clients
domaine: Identité
version: 1.3
date: 2026-10-20
---

# Procédure de traitement des doublons clients

Un doublon est un même client (personne physique ou morale) enregistré plusieurs fois dans le référentiel. Les doublons faussent la vision consolidée du risque d'un client, multiplient les envois et peuvent masquer un contournement des mesures de vigilance.

## Types de doublons détectés

Le moteur Data Quality détecte deux types de doublons :

- Doublon sur pièce d'identité (règle ID_DOUBLON_PIECE, gravité Critique, dimension Unicité) : plusieurs clients partagent le même type et le même numéro de pièce. C'est un doublon certain, sauf erreur de saisie du numéro de pièce.
- Doublon probable (règle ID_DOUBLON_PROBABLE, gravité Haute, dimension Unicité) : deux personnes physiques ont la même date de naissance et des noms et prénoms similaires, avec une pièce différente ou absente. La similarité est calculée par rapprochement flou ; le seuil est fixé à 90 sur 100 dans la configuration du moteur (paramètre doublon_seuil_similarite). Un doublon probable est une présomption qui doit toujours être confirmée.

## Proposition de fusion

Pour chaque groupe de doublons, le moteur produit une proposition de correction de type FUSION_DOUBLON dans la table DQ_CORRECTION :

- le client maître proposé est le client le plus ancien du groupe (date de création la plus ancienne) ;
- les autres clients du groupe sont proposés à la fusion vers ce client maître.

Une fusion de doublons n'est jamais automatique : la proposition porte la mention auto_applicable = faux.

## Étapes de traitement

1. Le Data Steward Identité extrait la liste des propositions FUSION_DOUBLON depuis la page Identité du tableau de bord (focus doublons) ou la page Détail.
2. L'agence de rattachement du client maître vérifie les justificatifs d'identité des deux fiches.
3. Pour un doublon probable, l'agence confirme qu'il s'agit bien de la même personne (même pièce d'identité, même adresse, même téléphone). En cas de doute, le client est contacté. Deux homonymes nés le même jour ne doivent pas être fusionnés.
4. Le Back-office Référentiel réalise la fusion dans le système cœur bancaire : transfert des comptes et contrats vers le client maître, conservation de la pièce d'identité la plus récente, clôture de la fiche secondaire.
5. Si les deux fiches portent des niveaux de risque différents, le niveau le plus élevé est conservé et la Direction Conformité est informée.

## Délai

Les doublons sur pièce d'identité relèvent d'une règle critique : délai maximal de 30 jours après la première détection. Les doublons probables relèvent d'une règle de gravité haute : 60 jours.

## Prévention

- Avant toute création de client, l'agence recherche le client par numéro de pièce, puis par nom et date de naissance.
- La création d'un client dont la pièce existe déjà doit être bloquée par le système cœur bancaire ; un contournement doit être justifié et validé par le responsable d'agence.
