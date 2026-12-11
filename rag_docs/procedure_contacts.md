---
titre: Procédure de correction des données de contact
domaine: Contacts
version: 1.1
date: 2026-09-30
---

# Procédure de correction des données de contact

Les données de contact (téléphone, email, adresse postale) permettent de joindre le client pour les alertes de sécurité, les relances KYC et les envois réglementaires. Dix règles du domaine Contacts les contrôlent (règles CTC_*).

## Formats attendus

- Téléphone : format tunisien +216 suivi de 8 chiffres (exemple : +21698123456), ou format international E.164 pour un numéro étranger.
- Email : format local@domaine.ext, en minuscules, sans espace.
- Code postal : 4 chiffres pour un client résidant en Tunisie.

## Corrections automatiques

Certaines valeurs sont mises sous leur forme standard par simple normalisation, sans changer le sens de la donnée. Ces normalisations ne sont rattachées à aucune règle : elles portent aussi sur des valeurs déjà valides mais saisies sous une forme non standard (par exemple un numéro sans indicatif). Le moteur les propose dans la table DQ_CORRECTION avec la mention auto_applicable = vrai :

| Type de correction | Exemple | Champ |
|---|---|---|
| NORMALISATION_TEL | 98 123 456 devient +21698123456 | telephone |
| NORMALISATION_EMAIL | " Ali.Ben@Gmail.com " devient ali.ben@gmail.com | email |
| NORMALISATION_NOM | " trabelsi " devient TRABELSI (prénom en casse titre) | nom, prenom |

Ces corrections sont appliquées en lot par le Back-office Référentiel, après validation du Data Steward Contacts, avec la commande du moteur apply-corrections. Elles représentent la grande majorité des propositions de nettoyage. Un rapport de simulation est toujours produit avant l'application effective.

## Corrections manuelles

Les anomalies suivantes ne peuvent pas être corrigées automatiquement et demandent un contact avec le client :

- Téléphone non renseigné (CTC_TEL_VIDE) : collecter le numéro lors du prochain contact.
- Téléphone fictif (CTC_TEL_FICTIF) : un numéro factice comme 00000000 ou 12345678 a été saisi pour contourner un champ obligatoire ; obtenir le vrai numéro.
- Téléphone partagé (CTC_TEL_PARTAGE) : un même numéro est rattaché à plus de 3 clients (paramètre tel_partage_max_clients). Il s'agit souvent du numéro de l'agence, d'un intermédiaire ou d'un employeur ; vérifier chaque fiche.
- Email jetable (CTC_EMAIL_JETABLE) : les domaines yopmail.com, mailinator.com, tempmail.com, guerrillamail.com, 10minutemail.com et trashmail.com ne sont pas acceptés ; demander une adresse durable.
- Adresse ou ville non renseignée (CTC_ADRESSE_VIDE, CTC_VILLE_VIDE) : l'adresse est obligatoire ; la collecter avec un justificatif de domicile de moins de 3 mois.

## Priorités

1. Adresse non renseignée (gravité Haute) : obligatoire pour les envois réglementaires.
2. Téléphone : absent, fictif ou partagé (gravité Moyenne), car c'est le canal des alertes de sécurité.
3. Email non renseigné ou jetable (gravité Basse).

## Bonnes pratiques de saisie

- Saisir le téléphone au format international complet, sans espace.
- Ne jamais saisir le numéro de l'agence ou celui du conseiller à la place de celui du client.
- Laisser l'email vide plutôt que saisir une adresse fictive : une valeur vide est détectée et peut être relancée.
