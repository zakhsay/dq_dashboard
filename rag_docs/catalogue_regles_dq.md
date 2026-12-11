---
titre: Catalogue des règles de qualité des données du référentiel client
domaine: Transverse
version: 1.2
date: 2026-12-01
---

# Catalogue des règles de qualité des données du référentiel client

Ce catalogue décrit les 35 règles exécutées par le moteur Data Quality sur le référentiel client (table REF_CLIENT). Chaque règle appartient à un domaine (Identité, Réglementaire, Contacts) et à une dimension de qualité (Complétude, Validité, Unicité, Cohérence, Conformité).

## Gravité, poids et seuil

La gravité d'une règle fixe son poids dans le score DQ pondéré et son seuil de conformité. Le taux de conformité d'une règle est calculé sur sa population contrôlée : (contrôles − anomalies) / contrôles.

| Gravité | Poids dans le score | Seuil de conformité |
|---|---|---|
| Critique | 5 | 98 % |
| Haute | 3 | 97 % |
| Moyenne | 2 | 95 % |
| Basse | 1 | 90 % |

Une règle dont le taux de conformité est inférieur à son seuil déclenche une alerte SEUIL_REGLE.

## Règles du domaine Identité

### ID_NOM_VIDE — Nom non renseigné

- Identifiant : ID_NOM_VIDE
- Domaine : Identité
- Dimension : Complétude
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : nom
- Population contrôlée : Personnes physiques
- Description : Le nom d'une personne physique est vide.
- Justification : Sans nom, le client ne peut être identifié ni rapproché des listes de sanctions et de gel des avoirs.

### ID_PRENOM_VIDE — Prénom non renseigné

- Identifiant : ID_PRENOM_VIDE
- Domaine : Identité
- Dimension : Complétude
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : prenom
- Population contrôlée : Personnes physiques
- Description : Le prénom d'une personne physique est vide.
- Justification : Le prénom est nécessaire au filtrage des listes de sanctions et à la détection des doublons.

### ID_RS_VIDE — Raison sociale non renseignée

- Identifiant : ID_RS_VIDE
- Domaine : Identité
- Dimension : Complétude
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : raison_sociale
- Population contrôlée : Personnes morales
- Description : La raison sociale d'une personne morale est vide.
- Justification : La raison sociale est l'identifiant légal d'une personne morale ; son absence empêche toute vérification au registre national des entreprises.

### ID_DNAIS_VIDE — Date de naissance non renseignée

- Identifiant : ID_DNAIS_VIDE
- Domaine : Identité
- Dimension : Complétude
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : date_naissance
- Population contrôlée : Personnes physiques
- Description : La date de naissance d'une personne physique est vide.
- Justification : La date de naissance sert à distinguer les homonymes (filtrage des sanctions, détection des doublons) et à vérifier la capacité juridique.

### ID_DNAIS_INVALIDE — Date de naissance invalide

- Identifiant : ID_DNAIS_INVALIDE
- Domaine : Identité
- Dimension : Validité
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : date_naissance
- Population contrôlée : Personnes physiques avec date de naissance
- Description : Date de naissance future ou âge supérieur à l'âge maximal paramétré.
- Justification : Une date future ou un âge supérieur à l'âge maximal paramétré (120 ans) révèle une erreur de saisie ou une date par défaut.

### ID_NOM_CARACTERES — Caractères invalides dans le nom / prénom

- Identifiant : ID_NOM_CARACTERES
- Domaine : Identité
- Dimension : Validité
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : nom
- Population contrôlée : Personnes physiques avec nom renseigné
- Description : Présence de chiffres ou de caractères spéciaux dans le nom ou le prénom.
- Justification : Des chiffres ou des caractères spéciaux dans un nom dégradent le filtrage des listes de sanctions, qui repose sur la comparaison de chaînes.

### ID_SEXE_CIVILITE — Incohérence sexe / civilité

- Identifiant : ID_SEXE_CIVILITE
- Domaine : Identité
- Dimension : Cohérence
- Gravité : Basse (poids 1)
- Seuil de conformité : 90 %
- Champ contrôlé : civilite
- Population contrôlée : Personnes physiques avec sexe et civilité renseignés
- Description : La civilité (M., Mme, Mlle) ne correspond pas au sexe déclaré.
- Justification : Contrôle de cohérence à faible enjeu : une civilité erronée affecte surtout la qualité des courriers adressés au client.

### ID_DOUBLON_PIECE — Doublon sur pièce d'identité

- Identifiant : ID_DOUBLON_PIECE
- Domaine : Identité
- Dimension : Unicité
- Gravité : Critique (poids 5)
- Seuil de conformité : 98 %
- Champ contrôlé : num_piece
- Population contrôlée : Clients avec pièce renseignée
- Description : Plusieurs clients partagent le même type et numéro de pièce d'identité.
- Justification : Deux clients avec la même pièce d'identité faussent la vision consolidée du risque d'un client et peuvent masquer un contournement de plafonds ou de mesures de vigilance.

### ID_DOUBLON_PROBABLE — Doublon probable (identité similaire)

- Identifiant : ID_DOUBLON_PROBABLE
- Domaine : Identité
- Dimension : Unicité
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : nom
- Population contrôlée : Personnes physiques avec nom, prénom et date de naissance
- Description : Même date de naissance et nom/prénom similaires (rapprochement flou) avec une pièce différente ou absente.
- Justification : Rapprochement flou (similarité nom + prénom ≥ 90 sur 100, à date de naissance égale) : il détecte les doublons créés avec une pièce différente ou absente. Les résultats sont des présomptions à valider.

## Règles du domaine Réglementaire (KYC, LBC/FT, FATCA)

### KYC_PIECE_VIDE — Pièce d'identité non renseignée

- Identifiant : KYC_PIECE_VIDE
- Domaine : Réglementaire
- Dimension : Complétude
- Gravité : Critique (poids 5)
- Seuil de conformité : 98 %
- Champ contrôlé : num_piece
- Population contrôlée : Tous les clients
- Description : Type ou numéro de pièce d'identité absent.
- Justification : L'identification du client sur la base d'un document officiel est une obligation de vigilance LBC/FT : sans pièce, la relation d'affaires n'est pas conforme.

### KYC_CIN_FORMAT — Format CIN invalide

- Identifiant : KYC_CIN_FORMAT
- Domaine : Réglementaire
- Dimension : Validité
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : num_piece
- Population contrôlée : Clients avec pièce de type CIN
- Description : Le numéro de CIN doit comporter exactement 8 chiffres.
- Justification : La carte d'identité nationale tunisienne comporte 8 chiffres ; un format invalide empêche toute vérification du document.

### KYC_PASSEPORT_FORMAT — Format passeport invalide

- Identifiant : KYC_PASSEPORT_FORMAT
- Domaine : Réglementaire
- Dimension : Validité
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : num_piece
- Population contrôlée : Clients avec pièce de type PASSEPORT
- Description : Le numéro de passeport doit comporter 6 à 9 caractères alphanumériques dont au moins un chiffre.
- Justification : Contrôle de vraisemblance du numéro de passeport (6 à 9 caractères alphanumériques dont au moins un chiffre).

### KYC_MF_FORMAT — Format matricule fiscal invalide

- Identifiant : KYC_MF_FORMAT
- Domaine : Réglementaire
- Dimension : Validité
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : num_piece
- Population contrôlée : Personnes morales avec matricule fiscal
- Description : Le matricule fiscal doit respecter le format 1234567A ou 1234567A/B/C/000.
- Justification : Le matricule fiscal identifie une personne morale auprès de l'administration fiscale ; son format est normalisé.

### KYC_PIECE_EXPIREE — Pièce d'identité expirée

- Identifiant : KYC_PIECE_EXPIREE
- Domaine : Réglementaire
- Dimension : Conformité
- Gravité : Critique (poids 5)
- Seuil de conformité : 98 %
- Champ contrôlé : date_expiration_piece
- Population contrôlée : Clients avec passeport ou carte de séjour datés
- Description : La date d'expiration du passeport ou de la carte de séjour est dépassée.
- Justification : Une pièce d'identité expirée ne permet plus de justifier l'identité du client : la mise à jour du dossier est obligatoire.

### KYC_EXPIRATION_VIDE — Date d'expiration de pièce absente

- Identifiant : KYC_EXPIRATION_VIDE
- Domaine : Réglementaire
- Dimension : Complétude
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : date_expiration_piece
- Population contrôlée : Clients avec passeport ou carte de séjour
- Description : Passeport ou carte de séjour sans date d'expiration.
- Justification : Sans date d'expiration, l'expiration de la pièce ne peut pas être surveillée.

### KYC_REVUE_ECHUE — Revue KYC échue

- Identifiant : KYC_REVUE_ECHUE
- Domaine : Réglementaire
- Dimension : Conformité
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : date_dernier_kyc
- Population contrôlée : Tous les clients
- Description : La dernière revue KYC dépasse la périodicité autorisée pour le niveau de risque (12/24/36 mois).
- Justification : La vigilance constante impose de revoir le dossier KYC selon une périodicité fonction du risque : 12 mois (risque élevé), 24 mois (moyen), 36 mois (faible).

### KYC_RISQUE_VIDE — Niveau de risque non renseigné

- Identifiant : KYC_RISQUE_VIDE
- Domaine : Réglementaire
- Dimension : Complétude
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : niveau_risque
- Population contrôlée : Tous les clients
- Description : Le niveau de risque LAB-FT est vide ou hors référentiel (FAIBLE, MOYEN, ELEVE).
- Justification : La classification du risque LBC/FT (FAIBLE, MOYEN, ELEVE) conditionne les mesures de vigilance et la périodicité de revue.

### KYC_PEP_RISQUE — PEP sans risque élevé

- Identifiant : KYC_PEP_RISQUE
- Domaine : Réglementaire
- Dimension : Conformité
- Gravité : Critique (poids 5)
- Seuil de conformité : 98 %
- Champ contrôlé : niveau_risque
- Population contrôlée : Personnes physiques PEP
- Description : Une personne politiquement exposée doit être classée en risque ELEVE.
- Justification : Une personne politiquement exposée (PEP) est soumise à des mesures de vigilance renforcées et doit être classée en risque ELEVE.

### KYC_FATCA_VIDE — Statut FATCA non renseigné

- Identifiant : KYC_FATCA_VIDE
- Domaine : Réglementaire
- Dimension : Complétude
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : fatca_statut
- Population contrôlée : Tous les clients
- Description : Le statut FATCA est absent.
- Justification : Le statut FATCA est nécessaire aux déclarations fiscales prévues par l'accord FATCA.

### KYC_FATCA_INDICE_US — Indice US non documenté

- Identifiant : KYC_FATCA_INDICE_US
- Domaine : Réglementaire
- Dimension : Cohérence
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : fatca_statut
- Population contrôlée : Clients présentant un indice US
- Description : Nationalité, résidence ou téléphone américain sans statut FATCA US_PERSON.
- Justification : Un indice d'américanité (nationalité ou résidence US, téléphone +1) impose de documenter le statut FATCA du client (auto-certification) ; sans documentation, le client doit être traité comme US_PERSON.

### KYC_PROFESSION_VIDE — Profession non renseignée

- Identifiant : KYC_PROFESSION_VIDE
- Domaine : Réglementaire
- Dimension : Complétude
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : profession
- Population contrôlée : Personnes physiques
- Description : La profession d'une personne physique est vide.
- Justification : La profession permet d'apprécier la cohérence des opérations avec le profil du client (connaissance de l'activité).

### KYC_NAT_RES_VIDE — Nationalité ou pays de résidence absent

- Identifiant : KYC_NAT_RES_VIDE
- Domaine : Réglementaire
- Dimension : Complétude
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : nationalite
- Population contrôlée : Tous les clients
- Description : La nationalité ou le pays de résidence n'est pas renseigné.
- Justification : Nationalité et pays de résidence déterminent le régime applicable (résident / non-résident) et l'exposition aux pays à risque.

### KYC_NAT_DOC — Incohérence nationalité / pièce

- Identifiant : KYC_NAT_DOC
- Domaine : Réglementaire
- Dimension : Cohérence
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : type_piece
- Population contrôlée : Personnes physiques avec nationalité et pièce renseignées
- Description : Un Tunisien résident doit présenter une CIN ; un étranger ne peut pas présenter une CIN.
- Justification : Un Tunisien résident doit être identifié par sa CIN ; un étranger ne peut pas présenter de CIN. Une incohérence signale une erreur de saisie de la nationalité ou du type de pièce.

### KYC_RES_DOC — Étranger résident sans carte de séjour

- Identifiant : KYC_RES_DOC
- Domaine : Réglementaire
- Dimension : Cohérence
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : type_piece
- Population contrôlée : Personnes physiques étrangères résidant en Tunisie
- Description : Un étranger résidant en Tunisie doit présenter une carte de séjour.
- Justification : Un étranger résidant en Tunisie doit présenter une carte de séjour en cours de validité.

### KYC_RES_STATUT — Incohérence pays / statut de résidence

- Identifiant : KYC_RES_STATUT
- Domaine : Réglementaire
- Dimension : Cohérence
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : statut_residence
- Population contrôlée : Clients avec pays et statut de résidence renseignés
- Description : Le statut RESIDENT doit correspondre à un pays de résidence TN (et inversement).
- Justification : Le statut RESIDENT / NON_RESIDENT doit correspondre au pays de résidence (TN pour un résident) ; il détermine notamment la réglementation des changes applicable aux comptes.

## Règles du domaine Contacts

### CTC_TEL_VIDE — Téléphone non renseigné

- Identifiant : CTC_TEL_VIDE
- Domaine : Contacts
- Dimension : Complétude
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : telephone
- Population contrôlée : Tous les clients
- Description : Aucun numéro de téléphone.
- Justification : Le téléphone est le principal canal de contact (alertes de sécurité, relances KYC).

### CTC_TEL_FORMAT — Format téléphone invalide

- Identifiant : CTC_TEL_FORMAT
- Domaine : Contacts
- Dimension : Validité
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : telephone
- Population contrôlée : Clients avec téléphone
- Description : Le numéro ne respecte ni le format tunisien (+216 suivi de 8 chiffres) ni le format international E.164.
- Justification : Format attendu : +216 suivi de 8 chiffres, ou format international E.164. Les numéros mal formatés sont en majorité normalisables automatiquement.

### CTC_TEL_FICTIF — Téléphone fictif

- Identifiant : CTC_TEL_FICTIF
- Domaine : Contacts
- Dimension : Validité
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : telephone
- Population contrôlée : Clients avec téléphone
- Description : Numéro factice (chiffres identiques, suites 12345678...).
- Justification : Un numéro factice (00000000, 12345678...) est saisi pour contourner un champ obligatoire ; le client n'est pas joignable.

### CTC_TEL_PARTAGE — Téléphone partagé par plusieurs clients

- Identifiant : CTC_TEL_PARTAGE
- Domaine : Contacts
- Dimension : Unicité
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : telephone
- Population contrôlée : Clients avec téléphone valide
- Description : Un même numéro est rattaché à un nombre de clients supérieur au seuil paramétré.
- Justification : Au-delà de 3 clients partageant un même numéro, le rattachement est suspect (numéro d'agence ou d'intermédiaire saisi à la place de celui du client).

### CTC_EMAIL_VIDE — Email non renseigné

- Identifiant : CTC_EMAIL_VIDE
- Domaine : Contacts
- Dimension : Complétude
- Gravité : Basse (poids 1)
- Seuil de conformité : 90 %
- Champ contrôlé : email
- Population contrôlée : Tous les clients
- Description : Aucune adresse email.
- Justification : L'email est un canal secondaire : gravité basse, mais il conditionne la banque à distance et l'envoi de relevés électroniques.

### CTC_EMAIL_FORMAT — Format email invalide

- Identifiant : CTC_EMAIL_FORMAT
- Domaine : Contacts
- Dimension : Validité
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : email
- Population contrôlée : Clients avec email
- Description : L'adresse email ne respecte pas le format local@domaine.ext.
- Justification : Format attendu : local@domaine.ext. Les erreurs de casse et d'espaces sont corrigées automatiquement.

### CTC_EMAIL_JETABLE — Email jetable

- Identifiant : CTC_EMAIL_JETABLE
- Domaine : Contacts
- Dimension : Validité
- Gravité : Basse (poids 1)
- Seuil de conformité : 90 %
- Champ contrôlé : email
- Population contrôlée : Clients avec email valide
- Description : L'adresse email utilise un domaine d'adresses jetables.
- Justification : Les domaines d'adresses jetables (yopmail.com, mailinator.com, tempmail.com, guerrillamail.com, 10minutemail.com, trashmail.com) ne permettent pas un contact durable.

### CTC_ADRESSE_VIDE — Adresse non renseignée

- Identifiant : CTC_ADRESSE_VIDE
- Domaine : Contacts
- Dimension : Complétude
- Gravité : Haute (poids 3)
- Seuil de conformité : 97 %
- Champ contrôlé : adresse
- Population contrôlée : Tous les clients
- Description : L'adresse postale est vide.
- Justification : L'adresse est une donnée d'identification obligatoire et sert aux envois réglementaires.

### CTC_VILLE_VIDE — Ville non renseignée

- Identifiant : CTC_VILLE_VIDE
- Domaine : Contacts
- Dimension : Complétude
- Gravité : Moyenne (poids 2)
- Seuil de conformité : 95 %
- Champ contrôlé : ville
- Population contrôlée : Tous les clients
- Description : La ville est vide.
- Justification : La ville est nécessaire aux envois postaux et à l'analyse géographique du portefeuille.

### CTC_CP_FORMAT — Code postal invalide

- Identifiant : CTC_CP_FORMAT
- Domaine : Contacts
- Dimension : Validité
- Gravité : Basse (poids 1)
- Seuil de conformité : 90 %
- Champ contrôlé : code_postal
- Population contrôlée : Clients résidant en Tunisie
- Description : Pour un résident en Tunisie, le code postal doit comporter 4 chiffres.
- Justification : Pour un résident en Tunisie, le code postal comporte 4 chiffres.
