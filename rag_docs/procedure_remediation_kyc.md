---
titre: Procédure de remédiation des anomalies KYC
domaine: Réglementaire
version: 2.0
date: 2026-11-15
---

# Procédure de remédiation des anomalies KYC

Cette procédure s'applique aux anomalies du domaine Réglementaire détectées par le moteur Data Quality (règles KYC_*). Elle complète la politique de gouvernance des données et s'impose aux agences, à la Direction Conformité et au Back-office Référentiel.

## Objet et périmètre

Les anomalies KYC portent sur l'identification du client, sa classification de risque LBC/FT et son statut FATCA. Elles exposent la banque à un risque de non-conformité réglementaire. Seize règles sont concernées : pièce d'identité (absence, format CIN, passeport ou matricule fiscal, expiration), revue KYC, niveau de risque, statut PEP, FATCA, profession, nationalité et résidence.

## Rôles

- Le chargé de clientèle de l'agence de rattachement contacte le client et collecte les justificatifs.
- Le Back-office Référentiel saisit les corrections dans le système cœur bancaire, après contrôle des justificatifs.
- La Direction Conformité est propriétaire des données KYC (Data Owner) : elle arbitre les cas litigieux et valide toute reclassification de risque.
- Le Data Steward KYC suit l'avancement dans le tableau de bord Data Quality et relance les agences en retard.

## Délais de traitement

Le délai court à partir de la première détection de l'anomalie (colonne date_premiere_detection du registre DQ_ANOMALY).

| Gravité de la règle | Délai maximal de correction |
|---|---|
| Critique | 30 jours |
| Haute | 60 jours |
| Moyenne | 90 jours |
| Basse | 180 jours |

Une anomalie critique encore ouverte après 90 jours déclenche une alerte d'ancienneté (type ANCIENNETE) dans le tableau de bord et une escalade au Comité de gouvernance des données.

## Pièce d'identité absente, invalide ou expirée

Règles concernées : KYC_PIECE_VIDE, KYC_CIN_FORMAT, KYC_PASSEPORT_FORMAT, KYC_MF_FORMAT, KYC_PIECE_EXPIREE, KYC_EXPIRATION_VIDE.

1. Vérifier dans la gestion électronique de documents si une copie valide de la pièce existe déjà ; si oui, corriger la saisie (numéro, type, date d'expiration).
2. Sinon, contacter le client par téléphone puis par courrier, en demandant une pièce en cours de validité.
3. Pour une pièce expirée, appliquer la relance graduée : premier contact à J+0, relance écrite à J+15, second rappel à J+30.
4. Sans réponse 30 jours après le second rappel pour une pièce expirée, la Direction Conformité peut décider de restreindre les opérations du client (blocage des opérations au débit hors domiciliation du salaire), conformément à la politique LBC/FT.
5. Une CIN doit comporter exactement 8 chiffres ; un passeport, 6 à 9 caractères alphanumériques dont au moins un chiffre ; un matricule fiscal, le format 1234567A ou 1234567A/B/C/000.

## Revue KYC échue

Règle concernée : KYC_REVUE_ECHUE. La périodicité de revue dépend du niveau de risque : 12 mois pour un risque ELEVE, 24 mois pour un risque MOYEN, 36 mois pour un risque FAIBLE.

1. Planifier un entretien de mise à jour avec le client (situation professionnelle, revenus, adresse, origine des fonds pour les risques élevés).
2. Mettre à jour la fiche et la date de dernière revue KYC (date_dernier_kyc).
3. Réévaluer le niveau de risque si la situation du client a changé.

## Niveau de risque et PEP

Règles concernées : KYC_RISQUE_VIDE, KYC_PEP_RISQUE.

- Le niveau de risque doit appartenir au référentiel FAIBLE, MOYEN, ELEVE. Une valeur vide ou hors référentiel est renseignée par le chargé de clientèle à partir de la grille de cotation du risque, puis validée par la Conformité.
- Une personne politiquement exposée (PEP) doit être classée en risque ELEVE. Toute anomalie KYC_PEP_RISQUE est transmise sous 48 heures ouvrées à la Direction Conformité, qui reclasse le client et vérifie que les mesures de vigilance renforcée ont été appliquées (approbation de la relation par la direction, origine des fonds, suivi renforcé des opérations).
- Le déclassement d'un client PEP n'est jamais effectué en agence.

## FATCA

Règles concernées : KYC_FATCA_VIDE, KYC_FATCA_INDICE_US.

- Un indice d'américanité est une nationalité américaine, une résidence aux États-Unis ou un numéro de téléphone en +1.
- En présence d'un indice, le client doit fournir une auto-certification (formulaire W-9 s'il est contribuable américain, W-8BEN accompagné d'une justification sinon).
- Sans documentation dans un délai de 90 jours, le client est traité comme US_PERSON pour les déclarations FATCA.

## Cohérence nationalité, résidence et pièce

Règles concernées : KYC_NAT_RES_VIDE, KYC_NAT_DOC, KYC_RES_DOC, KYC_RES_STATUT.

- Un Tunisien résident doit être identifié par sa CIN ; un étranger ne peut pas présenter de CIN.
- Un étranger résidant en Tunisie doit présenter une carte de séjour en cours de validité.
- Le statut RESIDENT correspond à un pays de résidence TN ; le statut NON_RESIDENT à un autre pays.
- Le moteur propose une correction du statut de résidence déduite du pays de résidence (type DEDUCTION_RESIDENCE). Cette proposition n'est jamais appliquée automatiquement : elle doit être validée par le Back-office Référentiel, car un changement de statut de résidence modifie le régime de change du compte.

## Clôture

Une anomalie est considérée comme corrigée lorsqu'elle n'est plus détectée lors du snapshot suivant. Le registre DQ_ANOMALY passe alors son statut de OUVERTE à CORRIGEE et renseigne la date de correction. Aucune clôture manuelle n'est possible : seule la correction de la donnée source fait disparaître l'anomalie.
