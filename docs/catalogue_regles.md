# Catalogue des règles de contrôle qualité

35 règles — généré depuis `config/rules.yaml` (`python -m dq_engine catalogue`).

## Contacts

| Règle | Libellé | Dimension | Gravité (poids) | Champ | Population | Description |
|---|---|---|---|---|---|---|
| `CTC_ADRESSE_VIDE` | Adresse non renseignée | Complétude | Haute (3) | `adresse` | Tous les clients | L'adresse postale est vide. |
| `CTC_EMAIL_FORMAT` | Format email invalide | Validité | Moyenne (2) | `email` | Clients avec email | L'adresse email ne respecte pas le format local@domaine.ext. |
| `CTC_TEL_FICTIF` | Téléphone fictif | Validité | Moyenne (2) | `telephone` | Clients avec téléphone | Numéro factice (chiffres identiques, suites 12345678...). |
| `CTC_TEL_FORMAT` | Format téléphone invalide | Validité | Moyenne (2) | `telephone` | Clients avec téléphone | Le numéro ne respecte ni le format tunisien (+216 suivi de 8 chiffres) ni le format international E.164. |
| `CTC_TEL_PARTAGE` | Téléphone partagé par plusieurs clients | Unicité | Moyenne (2) | `telephone` | Clients avec téléphone valide | Un même numéro est rattaché à un nombre de clients supérieur au seuil paramétré. |
| `CTC_TEL_VIDE` | Téléphone non renseigné | Complétude | Moyenne (2) | `telephone` | Tous les clients | Aucun numéro de téléphone. |
| `CTC_VILLE_VIDE` | Ville non renseignée | Complétude | Moyenne (2) | `ville` | Tous les clients | La ville est vide. |
| `CTC_CP_FORMAT` | Code postal invalide | Validité | Basse (1) | `code_postal` | Clients résidant en Tunisie | Pour un résident en Tunisie, le code postal doit comporter 4 chiffres. |
| `CTC_EMAIL_JETABLE` | Email jetable | Validité | Basse (1) | `email` | Clients avec email valide | L'adresse email utilise un domaine d'adresses jetables. |
| `CTC_EMAIL_VIDE` | Email non renseigné | Complétude | Basse (1) | `email` | Tous les clients | Aucune adresse email. |

## Identité

| Règle | Libellé | Dimension | Gravité (poids) | Champ | Population | Description |
|---|---|---|---|---|---|---|
| `ID_DOUBLON_PIECE` | Doublon sur pièce d'identité | Unicité | Critique (5) | `num_piece` | Clients avec pièce renseignée | Plusieurs clients partagent le même type et numéro de pièce d'identité. |
| `ID_DNAIS_VIDE` | Date de naissance non renseignée | Complétude | Haute (3) | `date_naissance` | Personnes physiques | La date de naissance d'une personne physique est vide. |
| `ID_DOUBLON_PROBABLE` | Doublon probable (identité similaire) | Unicité | Haute (3) | `nom` | Personnes physiques avec nom, prénom et date de naissance | Même date de naissance et nom/prénom similaires (rapprochement flou) avec une pièce différente ou absente. |
| `ID_NOM_VIDE` | Nom non renseigné | Complétude | Haute (3) | `nom` | Personnes physiques | Le nom d'une personne physique est vide. |
| `ID_PRENOM_VIDE` | Prénom non renseigné | Complétude | Haute (3) | `prenom` | Personnes physiques | Le prénom d'une personne physique est vide. |
| `ID_RS_VIDE` | Raison sociale non renseignée | Complétude | Haute (3) | `raison_sociale` | Personnes morales | La raison sociale d'une personne morale est vide. |
| `ID_DNAIS_INVALIDE` | Date de naissance invalide | Validité | Moyenne (2) | `date_naissance` | Personnes physiques avec date de naissance | Date de naissance future ou âge supérieur à l'âge maximal paramétré. |
| `ID_NOM_CARACTERES` | Caractères invalides dans le nom / prénom | Validité | Moyenne (2) | `nom` | Personnes physiques avec nom renseigné | Présence de chiffres ou de caractères spéciaux dans le nom ou le prénom. |
| `ID_SEXE_CIVILITE` | Incohérence sexe / civilité | Cohérence | Basse (1) | `civilite` | Personnes physiques avec sexe et civilité renseignés | La civilité (M., Mme, Mlle) ne correspond pas au sexe déclaré. |

## Réglementaire

| Règle | Libellé | Dimension | Gravité (poids) | Champ | Population | Description |
|---|---|---|---|---|---|---|
| `KYC_PEP_RISQUE` | PEP sans risque élevé | Conformité | Critique (5) | `niveau_risque` | Personnes physiques PEP | Une personne politiquement exposée doit être classée en risque ELEVE. |
| `KYC_PIECE_EXPIREE` | Pièce d'identité expirée | Conformité | Critique (5) | `date_expiration_piece` | Clients avec passeport ou carte de séjour datés | La date d'expiration du passeport ou de la carte de séjour est dépassée. |
| `KYC_PIECE_VIDE` | Pièce d'identité non renseignée | Complétude | Critique (5) | `num_piece` | Tous les clients | Type ou numéro de pièce d'identité absent. |
| `KYC_CIN_FORMAT` | Format CIN invalide | Validité | Haute (3) | `num_piece` | Clients avec pièce de type CIN | Le numéro de CIN doit comporter exactement 8 chiffres. |
| `KYC_EXPIRATION_VIDE` | Date d'expiration de pièce absente | Complétude | Haute (3) | `date_expiration_piece` | Clients avec passeport ou carte de séjour | Passeport ou carte de séjour sans date d'expiration. |
| `KYC_FATCA_INDICE_US` | Indice US non documenté | Cohérence | Haute (3) | `fatca_statut` | Clients présentant un indice US | Nationalité, résidence ou téléphone américain sans statut FATCA US_PERSON. |
| `KYC_MF_FORMAT` | Format matricule fiscal invalide | Validité | Haute (3) | `num_piece` | Personnes morales avec matricule fiscal | Le matricule fiscal doit respecter le format 1234567A ou 1234567A/B/C/000. |
| `KYC_NAT_DOC` | Incohérence nationalité / pièce | Cohérence | Haute (3) | `type_piece` | Personnes physiques avec nationalité et pièce renseignées | Un Tunisien résident doit présenter une CIN ; un étranger ne peut pas présenter une CIN. |
| `KYC_NAT_RES_VIDE` | Nationalité ou pays de résidence absent | Complétude | Haute (3) | `nationalite` | Tous les clients | La nationalité ou le pays de résidence n'est pas renseigné. |
| `KYC_RES_DOC` | Étranger résident sans carte de séjour | Cohérence | Haute (3) | `type_piece` | Personnes physiques étrangères résidant en Tunisie | Un étranger résidant en Tunisie doit présenter une carte de séjour. |
| `KYC_REVUE_ECHUE` | Revue KYC échue | Conformité | Haute (3) | `date_dernier_kyc` | Tous les clients | La dernière revue KYC dépasse la périodicité autorisée pour le niveau de risque (12/24/36 mois). |
| `KYC_RISQUE_VIDE` | Niveau de risque non renseigné | Complétude | Haute (3) | `niveau_risque` | Tous les clients | Le niveau de risque LAB-FT est vide ou hors référentiel (FAIBLE, MOYEN, ELEVE). |
| `KYC_FATCA_VIDE` | Statut FATCA non renseigné | Complétude | Moyenne (2) | `fatca_statut` | Tous les clients | Le statut FATCA est absent. |
| `KYC_PASSEPORT_FORMAT` | Format passeport invalide | Validité | Moyenne (2) | `num_piece` | Clients avec pièce de type PASSEPORT | Le numéro de passeport doit comporter 6 à 9 caractères alphanumériques dont au moins un chiffre. |
| `KYC_PROFESSION_VIDE` | Profession non renseignée | Complétude | Moyenne (2) | `profession` | Personnes physiques | La profession d'une personne physique est vide. |
| `KYC_RES_STATUT` | Incohérence pays / statut de résidence | Cohérence | Moyenne (2) | `statut_residence` | Clients avec pays et statut de résidence renseignés | Le statut RESIDENT doit correspondre à un pays de résidence TN (et inversement). |
