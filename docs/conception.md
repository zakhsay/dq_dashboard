# Conception — Dashboard Data Quality du référentiel client

## 1. Objectifs

| Objectif | Réponse apportée |
|---|---|
| Mesurer la qualité du référentiel client selon des règles métier (KYC, identité, contacts) | Moteur de règles paramétrable : 35 règles, 5 dimensions qualité, 3 domaines |
| Suivre l'évolution dans le temps | Historisation par snapshot (`DQ_SNAPSHOT`, `DQ_SNAPSHOT_CLIENT`) et registre du cycle de vie (`DQ_ANOMALY`) |
| Permettre la correction | Détail ligne à ligne (`DQ_DETAIL`), propositions de nettoyage (`DQ_CORRECTION`) |
| Alerter les responsables | Alertes à seuils (`DQ_ALERT`) : règle, dégradation, agence, global, ancienneté |
| Piloter | Tableau de bord Power BI de 8 pages + page de détail |

## 2. Dimensions de qualité retenues

| Dimension | Question posée | Exemples |
|---|---|---|
| **Complétude** | La donnée obligatoire est-elle renseignée ? | Nom, pièce, profession, adresse |
| **Validité** | La donnée respecte-t-elle son format / domaine de valeurs ? | CIN sur 8 chiffres, téléphone +216, email |
| **Unicité** | L'entité est-elle représentée une seule fois ? | Doublon de pièce, doublon probable, téléphone partagé |
| **Cohérence** | Les données sont-elles cohérentes entre elles ? | Nationalité / pièce, pays / statut de résidence, sexe / civilité |
| **Conformité** | La donnée respecte-t-elle les obligations réglementaires ? | Pièce expirée, revue KYC échue, PEP non classé à risque élevé |

Chaque règle a une **gravité** (Critique, Haute, Moyenne, Basse), qui détermine :
- son **poids** dans le score pondéré (5 / 3 / 2 / 1) ;
- son **seuil** de conformité attendu (98 % / 97 % / 95 % / 90 %).

Le catalogue complet est dans [catalogue_regles.md](catalogue_regles.md).

## 3. Architecture

```mermaid
flowchart LR
    subgraph Sources
        RC[(REF_CLIENT)]
        RA[(REF_AGENCE)]
    end
    subgraph Moteur["Moteur DQ (Python)"]
        X[Extraction et<br/>préparation] --> R[Évaluation des<br/>35 règles]
        R --> H[Historisation]
        R --> L[Registre cycle<br/>de vie]
        H --> AL[Alertes]
        R --> C[Data cleaning]
    end
    subgraph DQ["Base DQ_BANK (SQL Server)"]
        S[(DQ_SNAPSHOT<br/>DQ_SNAPSHOT_CLIENT)]
        D[(DQ_DETAIL)]
        AN[(DQ_ANOMALY)]
        A[(DQ_ALERT)]
        CO[(DQ_CORRECTION)]
        RU[(DQ_RULE / DIM_*)]
    end
    CFG[/config.yaml<br/>rules.yaml/] --> Moteur
    RC --> X
    H --> S & D
    L --> AN
    AL --> A
    C --> CO
    DQ --> PBI[Power BI<br/>Import]
    C -. corrections auto validées .-> RC
```

**Principes de conception**
- **Règles déclaratives** : les métadonnées des règles (libellé, dimension, gravité, champ) sont décrites dans `rules.yaml` et chargées dans `DQ_RULE`. L'implémentation est une fonction Python enregistrée par décorateur (`@rule("ID")`). Pour ajouter une règle, on ajoute une entrée YAML et une fonction, sans toucher au moteur.
- **Population et anomalies** : chaque règle renvoie la *population contrôlée* (dénominateur) et les *anomalies* (numérateur). Le taux de conformité n'est donc calculé que sur les clients concernés : par exemple, la règle sur le format du passeport ne porte que sur les clients ayant un passeport.
- **Paramétrage** : les seuils, les périodicités KYC, la similarité des doublons et les domaines jetables sont externalisés dans `config.yaml`.
- **Idempotence** : relancer le moteur pour une même date remplace les lignes de ce snapshot sans créer de doublons.
- **Non-intrusif** : le moteur ne modifie jamais `REF_CLIENT`. Les corrections sont *proposées* ; seules les normalisations sûres peuvent être appliquées, explicitement (`apply-corrections --execute`).

## 4. Modèle de données

```mermaid
erDiagram
    DQ_RULE ||--o{ DQ_SNAPSHOT : rule_id
    DQ_RULE ||--o{ DQ_DETAIL : rule_id
    DQ_RULE ||--o{ DQ_ANOMALY : rule_id
    DQ_RULE ||--o{ DQ_ALERT : rule_id
    DQ_RULE ||--o{ DQ_CORRECTION : rule_id
    DIM_SNAPSHOT ||--o{ DQ_SNAPSHOT : snapshot_date
    DIM_SNAPSHOT ||--o{ DQ_SNAPSHOT_CLIENT : snapshot_date
    DIM_SNAPSHOT ||--o{ DQ_DETAIL : snapshot_date
    DIM_SNAPSHOT ||--o{ DQ_ALERT : snapshot_date
    REF_AGENCE ||--o{ DQ_SNAPSHOT : agence_code
    REF_AGENCE ||--o{ DQ_SNAPSHOT_CLIENT : agence_code
    REF_AGENCE ||--o{ DQ_DETAIL : agence_code
    DIM_SEGMENT ||--o{ DQ_SNAPSHOT : segment
    DIM_SEGMENT ||--o{ DQ_DETAIL : segment

    DQ_RULE { string rule_id PK
        string nom
        string dimension
        string domaine
        string gravite
        float poids
        float seuil }
    DQ_SNAPSHOT { bigint snapshot_id PK
        date snapshot_date
        string rule_id
        string agence_code
        string segment
        int nb_controles
        int nb_anomalies }
    DQ_SNAPSHOT_CLIENT { date snapshot_date
        string agence_code
        string segment
        int nb_clients
        int nb_clients_ko
        int nb_clients_ko_critique }
    DQ_DETAIL { bigint detail_id PK
        date snapshot_date
        string rule_id
        string client_id
        string champ
        string valeur
        date date_premiere_detection
        int anciennete_jours }
    DQ_ANOMALY { string anomaly_key PK
        string rule_id
        string client_id
        date date_premiere_detection
        date date_derniere_detection
        date date_correction
        string statut }
```

| Table | Grain | Rôle |
|---|---|---|
| `DQ_RULE` | 1 ligne / règle | Référentiel des règles (synchronisé depuis `rules.yaml` à chaque run) |
| `DQ_SNAPSHOT` | snapshot × règle × agence × segment | **Faits agrégés** : nombre de contrôles et d'anomalies. Base des scores et des tendances |
| `DQ_SNAPSHOT_CLIENT` | snapshot × agence × segment | Clients contrôlés, en anomalie et en anomalie critique (indicateur « % clients conformes ») |
| `DQ_DETAIL` | snapshot × règle × client | **Faits détaillés** : une ligne par anomalie, avec la valeur incriminée et l'ancienneté |
| `DQ_ANOMALY` | règle × client | Cycle de vie : 1re détection, dernière détection, date de correction, statut |
| `DQ_ALERT` | snapshot × alerte | Alertes générées |
| `DQ_CORRECTION` | client × champ | Propositions de nettoyage (dernier run) |
| `DQ_RUN_LOG` | run | Traçabilité des exécutions |
| `DIM_SNAPSHOT`, `DIM_SEGMENT` | — | Dimensions pour Power BI |

**Pourquoi deux niveaux (snapshot agrégé / détail) ?** L'agrégat est compact (environ 4 000 lignes par snapshot). Il permet de conserver un historique long et de calculer rapidement les tendances. Le détail sert à l'action (listes de correction, drill-through) et peut être purgé au-delà d'une période de rétention sans perdre les indicateurs.

**Registre du cycle de vie.** À chaque run, les anomalies présentes sont comparées au registre :
- une anomalie nouvelle est créée avec le statut `OUVERTE` ;
- une anomalie toujours présente voit sa date de dernière détection mise à jour ;
- une anomalie disparue passe au statut `CORRIGEE`, avec la date de correction ;
- une anomalie qui réapparaît est rouverte.

Le registre permet de calculer le taux de correction, le délai moyen de correction et l'ancienneté du stock.

## 5. Indicateurs

| KPI | Définition |
|---|---|
| Taux de conformité | (contrôles − anomalies) / contrôles |
| **Score DQ pondéré** | Σ poids × (contrôles − anomalies) / Σ poids × contrôles. Une anomalie critique pèse 5 fois plus qu'une anomalie basse |
| Score par dimension / domaine | Score DQ restreint aux règles de la dimension ou du domaine |
| % clients conformes | Clients sans aucune anomalie / clients contrôlés |
| Évolution (pts) | Écart de score avec le snapshot précédent |
| Taux de correction | Anomalies corrigées / (corrigées + ouvertes) |
| Délai moyen de correction | Moyenne (date de correction − date de première détection) |

## 6. Règles d'alerte

| Type | Déclencheur | Niveau |
|---|---|---|
| `SEUIL_GLOBAL` | Score DQ global < objectif (98,5 %) | Critique |
| `SEUIL_REGLE` | Taux d'une règle < seuil de sa gravité | Selon la gravité |
| `DEGRADATION_REGLE` | Baisse du taux d'une règle > 0,5 pt vs snapshot précédent | Majeure |
| `SEUIL_AGENCE` | Score DQ d'une agence < 97 % | Majeure (Critique si < 94 %) |
| `ANCIENNETE` | Anomalies critiques ouvertes depuis plus de 90 jours | Critique |

## 7. Data cleaning

| Type de correction | Exemple | Automatisable |
|---|---|---|
| `NORMALISATION_TEL` | `98 123 456` → `+21698123456` | Oui |
| `NORMALISATION_EMAIL` | ` Ali.Ben@Gmail.com ` → `ali.ben@gmail.com` | Oui |
| `NORMALISATION_NOM` | ` trabelsi ` → `TRABELSI` | Oui |
| `DEDUCTION_CIVILITE` | sexe F + `M.` → `Mme` | Non (à valider) |
| `DEDUCTION_RESIDENCE` | pays TN + `NON_RESIDENT` → `RESIDENT` | Non (à valider) |
| `FUSION_DOUBLON` | client le plus récent → client maître le plus ancien | Non (à valider) |

## 8. Ordonnancement

```
06:00  Planificateur de tâches Windows → scripts/run_dq.bat
         └─ python -m dq_engine run --export
              1. synchronisation DQ_RULE (rules.yaml)
              2. extraction REF_CLIENT
              3. évaluation des règles
              4. historisation, registre, alertes, corrections (une transaction)
              5. DQ_RUN_LOG
07:00  Actualisation planifiée du jeu de données Power BI (passerelle → SQL Server)
```
