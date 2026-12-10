# Dashboard Data Quality & Data Cleaning — Référentiel client bancaire

Suivi de la qualité des données référentielles clients : moteur de détection d'anomalies (Python), historisation
(SQL Server) et tableau de bord de pilotage (Power BI).

```
dq_dashboard/
├── config/
│   ├── config.yaml            # connexion, paramètres des contrôles, poids, seuils d'alerte
│   └── rules.yaml             # référentiel des 35 règles (→ table DQ_RULE)
├── dq_engine/                 # moteur DQ
│   ├── rules/                 # règles : identite.py, reglementaire.py, contacts.py
│   ├── extract.py             # lecture REF_CLIENT + colonnes normalisées
│   ├── runner.py              # orchestration d'un run (snapshot, détail, registre, alertes, corrections)
│   ├── alerts.py              # règles d'alerte
│   ├── cleaning.py            # propositions de nettoyage
│   ├── corrections.py         # application des corrections automatiques
│   ├── export.py              # export CSV pour Power BI
│   └── db.py                  # schéma SQL (SQLAlchemy) et accès base
├── simulation/                # générateur de référentiel fictif + historique
├── scripts/
│   ├── simulate_history.py    # génère les données et rejoue 12 mois de snapshots
│   ├── figures_synthese.py    # figures et chiffres clés de la synthèse (docs/figures)
│   ├── synthese_docx.py       # version Word de la synthèse (docs/synthese_resultats.docx)
│   └── run_dq.bat             # exécution planifiée quotidienne
├── powerbi/
│   ├── GUIDE_POWERBI.md       # construction pas à pas du rapport (8 pages + détail)
│   ├── build_powerbi_scripts.py
│   ├── mesures.tmdl           # 69 mesures DAX (vue TMDL) — généré
│   ├── mesures.dax            # mêmes mesures (vue de requête DAX) — généré
│   ├── relations.tmdl         # 19 relations du modèle en étoile — généré
│   ├── theme_dq.json          # thème du rapport
│   └── data/                  # export CSV des tables DQ
├── sql/
│   ├── ddl_sqlserver.sql      # schéma complet — généré
│   └── requetes_controle.sql  # requêtes d'analyse / validation
├── docs/
│   ├── conception.md          # architecture, modèle de données, KPI, alertes
│   ├── synthese_resultats.md  # synthèse commentée des résultats (figures par page)
│   └── catalogue_regles.md    # catalogue des règles — généré
└── tests/test_rules.py        # tests unitaires des règles
```

## Installation

```powershell
pip install -r requirements.txt
sqllocaldb start MSSQLLocalDB          # SQL Server LocalDB (ou modifier config.yaml)
```

Par défaut, la base `DQ_BANK` est créée sur `(localdb)\MSSQLLocalDB`. Pour fonctionner sans SQL Server, mettez
`database.backend: sqlite` dans `config/config.yaml`.

## Démarrage rapide (données simulées)

```powershell
python scripts/simulate_history.py --clients 20000 --months 12 --export   # ~4 min
```

Ce script :
1. génère un référentiel fictif d'environ 20 000 clients (15 agences, personnes physiques et morales) avec environ 13 000 anomalies injectées ;
2. rejoue le moteur sur 12 snapshots mensuels, avec des corrections progressives, une campagne de remédiation
   à l'agence de Kairouan (avril–juin 2026) et une dégradation de la qualité à Gafsa ;
3. alimente toutes les tables DQ et exporte les CSV dans `powerbi/data`.

## Utilisation du moteur

```powershell
python -m dq_engine init                       # crée la base et le schéma
python -m dq_engine run                        # snapshot du jour
python -m dq_engine run --as-of 2026-10-31 --export
python -m dq_engine apply-corrections          # simulation des corrections automatiques
python -m dq_engine apply-corrections --execute
python -m dq_engine ddl                        # régénère sql/ddl_sqlserver.sql
python -m dq_engine catalogue                  # régénère docs/catalogue_regles.md
python -m unittest discover -s tests           # tests
```

Sur des données réelles, alimentez `REF_CLIENT` et `REF_AGENCE` depuis le système cœur bancaire, par une vue
ou un ETL, avec les colonnes décrites dans `sql/ddl_sqlserver.sql`, puis planifiez `scripts/run_dq.bat`.

## Ajouter une règle

1. Déclarez-la dans `config/rules.yaml` (rule_id, libellé, dimension, domaine, gravité, champ).
2. Implémentez-la dans `dq_engine/rules/<domaine>.py` :

```python
@rule("CTC_EMAIL_DOMAINE_PRO")
def email_domaine_pro(df, ctx):
    pop = df._pm & match(df._email, EMAIL)                  # population contrôlée
    anomalies = df._email.str.endswith(("gmail.com", "yahoo.fr"))
    return RuleOutput(pop, anomalies, df.email)              # valeur restituée dans DQ_DETAIL
```

3. Ajoutez un test dans `tests/test_rules.py`. Le test `test_toutes_les_regles_sont_implementees` vérifie
   la correspondance entre YAML et code.

## Power BI

Voir [powerbi/GUIDE_POWERBI.md](powerbi/GUIDE_POWERBI.md).
