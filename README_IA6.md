# Module IA-6 — Assistant Data Quality (LLM local + RAG, orchestré par n8n)

Assistant conversationnel qui répond aux questions sur la qualité des données du référentiel client : règles, procédures,
indicateurs et résultats par agence. Tout tourne sur la machine ou le serveur de la banque : LLM **Ollama** local,
base vectorielle **Qdrant**, orchestration **n8n**. Aucun appel à un service cloud.

| Workflow | Rôle |
|---|---|
| **W1 — Ingestion documentaire** (`n8n/workflows/W1_ingestion.json`) | Lit `rag_docs/*.md`, découpe par section puis en morceaux d'environ 500 tokens (chevauchement 50), calcule les embeddings `bge-m3` et recrée la collection Qdrant `dq_docs`. Déclenchement manuel et quotidien (05:30). |
| **W2 — Assistant Data Quality** (`n8n/workflows/W2_assistant.json`) | Chat → recherche préalable (Qdrant, top 4, extraits ajoutés au message système) → agent (LLM local, température 0,1, mémoire de 5 messages, réponse limitée à 600 tokens) avec deux outils : recherche documentaire (Qdrant, top 4) et requête SQL validée sur `V_DQ_KPI_AGENCE` / `V_DQ_REGLES`. La réponse passe par un garde-fou de sortie, puis l'échange est journalisé dans `DQ_LLM_LOG`. |

```
rag_docs/                  corpus documentaire (7 fichiers, aucune donnée client)
n8n/workflows/             W1 et W2, importables dans n8n (générés par n8n/build_workflows.py)
n8n/prompts/system_w2.md   prompt système de l'agent
n8n/code/                  code des nœuds Code (découpage, validation SQL, garde-fou de sortie) et leurs tests Node
ollama/                    Modelfiles pour importer les modèles depuis des fichiers GGUF
sql/ia6_agent.sql          vues, journal DQ_LLM_LOG, logins dq_agent_ro / dq_llm_logger
sql/ia6_activer_tcp.ps1    accès TCP à SQL Server pour n8n (administrateur)
assistant_py/              version Python équivalente à W1 / W2 (même prompt, mêmes outils, même validation)
eval/                      30 questions de test, script d'évaluation, résultats
rapport/section_IA6_rag.md section du rapport de stage
```

## 1. Démarrage

Prérequis : Docker Desktop, Python 3.11+ avec `requirements.txt`, et la base `DQ_BANK` alimentée par le moteur DQ.

```powershell
# Conteneurs n8n + Qdrant, Ollama sur l'hôte, modèles téléchargés (le modèle de chat dépend de la RAM)
powershell -ExecutionPolicy Bypass -File setup.ps1          # Linux / macOS : ./setup.sh
python -m pip install -r requirements.txt

# Vues, journal et logins SQL (mots de passe générés dans .env, jamais dans le dépôt)
python scripts/ia6_setup_sql.py --generer
```

Choix automatique du modèle de chat : `llama3.1:8b` à partir de 16 Go de RAM, `qwen2.5:7b` à partir de 12 Go,
`qwen2.5:3b` en dessous. Pour imposer un modèle : `setup.ps1 -Model qwen2.5:7b`. Avec Docker Desktop (Windows, macOS),
`host.docker.internal` atteint Ollama même s'il n'écoute que sur 127.0.0.1 (vérifié). Avec Docker sous Linux, lancer
Ollama avec `OLLAMA_HOST=0.0.0.0` ou utiliser le profil `ollama` du docker-compose.

Interfaces : n8n sur http://localhost:5678, Qdrant sur http://localhost:6333/dashboard.

### Accès de n8n à SQL Server

n8n tourne dans Docker et se connecte en TCP. **LocalDB n'accepte pas les connexions TCP** : hébergez `DQ_BANK` sur une
instance Express ou Developer.

```powershell
# PowerShell administrateur : TCP 1433 + authentification mixte + pare-feu limité au réseau Docker/WSL
powershell -ExecutionPolicy Bypass -File sql\ia6_activer_tcp.ps1 -Instance SQLEXPRESS -Port 1433
# config/config.yaml : database.mssql.server = ".\SQLEXPRESS", puis
python scripts/simulate_history.py --clients 20000 --end 2026-12-10 --months 13 --export
python scripts/ia6_setup_sql.py --server .\SQLEXPRESS
```

## 2. Credentials à créer dans n8n

*Overview > Credentials > Create credential*. Les noms ci-dessous sont ceux attendus par les workflows ; après l'import,
ouvrez chaque nœud signalé en rouge et sélectionnez le credential correspondant.

| Credential (type n8n) | Nom | Paramètres |
|---|---|---|
| Ollama | `Ollama local` | Base URL : `http://host.docker.internal:11434` (ou `http://ollama:11434` avec le profil `ollama`) |
| Qdrant | `Qdrant local` | Qdrant URL : `http://qdrant:6333` ; API key : vide (port limité à 127.0.0.1) |
| Microsoft SQL | `DQ_BANK lecture (dq_agent_ro)` | Server : `host.docker.internal` ; Port : 1433 ; Database : `DQ_BANK` ; User : `dq_agent_ro` ; Password : `DQ_AGENT_PASSWORD` de `.env` ; TLS : désactivé en local |
| Microsoft SQL | `DQ_BANK journal (dq_llm_logger)` | Idem avec `dq_llm_logger` / `DQ_LOGGER_PASSWORD` |

Utilisation : `Ollama local` dans les nœuds Ollama et Embeddings des deux workflows ; `Qdrant local` dans les nœuds Qdrant ;
`DQ_BANK lecture` dans *Exécuter sur les vues* ; `DQ_BANK journal` dans *Journaliser (DQ_LLM_LOG)*.

## 3. Import et exécution des workflows

```powershell
docker compose exec n8n n8n import:workflow --input=/data/workflows/W1_ingestion.json
docker compose exec n8n n8n import:workflow --input=/data/workflows/W2_assistant.json
docker compose exec n8n n8n publish:workflow --id=dqW2Assistant001     # après création des credentials
```

Depuis Git Bash, préfixer par `MSYS_NO_PATHCONV=1` (sinon `/data/...` est converti en chemin Windows). Les workflows ont
des identifiants fixes (`dqW1Ingestion001`, `dqW2Assistant001`) : une réimportation les met à jour.

(ou *Overview > Create > Import from file*). Ensuite :

1. **W1** : associer les credentials, puis *Execute workflow*. Le corpus produit 87 morceaux dans `dq_docs`.
   Activer le workflow pour l'ingestion quotidienne.
2. **W2** : associer les credentials, enregistrer, puis **activer** le workflow. Le chat public est alors disponible à
   l'adresse `http://localhost:5678/webhook/b1f0c6a2-5d4e-4a7b-9c3d-2e8f1a6d0c42/chat` (variable `W2_CHAT_URL` de `.env`).

**Validation réelle (11/12/2026, n8n 3.5.6, Qdrant 1.20.3).** Les deux workflows s'importent, tous leurs types de
nœuds et versions existent dans n8n 3.5.6, et W2 s'active. W1 a été exécuté (`n8n execute --id=dqW1Ingestion001`) :
87 morceaux de dimension 1024 dans `dq_docs`, avec leurs métadonnées. W2 a répondu correctement via son webhook à une
question documentaire, tous ses nœuds s'exécutant (recherche préalable, agent, deux outils, garde-fou, journal). L'outil
SQL et la journalisation ont échoué proprement, faute d'accès TCP à SQL Server (instance LocalDB) : l'erreur est renvoyée
à l'agent, la réponse n'est pas bloquée. Ce test a révélé et fait corriger deux défauts du JSON initial (paramètre `name`
obligatoire de l'outil workflow, mémoire à relier aussi au Chat Trigger).

Après modification du prompt ou du code des nœuds : `python n8n/build_workflows.py [--modele qwen2.5:7b]`, puis réimporter.

## 4. Version Python équivalente (sans n8n)

Mêmes prompt, outils, validation SQL, mémoire et journalisation que W2 ; utile pour l'évaluation ou si n8n est
indisponible. Qdrant est utilisé en mode local (fichiers) quand le serveur ne répond pas.

```powershell
python -m assistant_py.ingestion                                  # W1
python -m assistant_py.assistant "Quel est le seuil d'une règle critique ?"
python -m assistant_py.assistant "Quelle agence a le score le plus faible ?" --mode llm_seul
```

## 5. Évaluation

```powershell
python eval/eval_rag.py --backend python                # RAG vs LLM seul, 30 questions → eval/resultats.md
# eval/resultats_iteration1.md : première itération (agent sans recherche préalable ni garde-fou de sortie)
python eval/eval_rag.py --backend n8n                   # W2 via son webhook (mode RAG)
python -m unittest discover -s tests                    # tests (validateur SQL JS/Python, découpage, notation)
```

## 6. Garde-fous

| Risque | Protection |
|---|---|
| Fuite de données vers l'extérieur | LLM, embeddings et base vectorielle locaux ; ports liés à 127.0.0.1 ; télémétrie n8n et Qdrant désactivée |
| Accès à des données client | Les vues n'exposent que des agrégats par agence et règle ; `DENY SELECT` explicite sur `REF_CLIENT`, `DQ_DETAIL`, `DQ_ANOMALY`, `DQ_CORRECTION` ; consigne de refus dans le prompt |
| Requête SQL dangereuse | Nœud Code de validation (SELECT unique, deux vues autorisées, sans commentaire ni mot-clé d'écriture ou d'administration, TOP 100), puis login `dq_agent_ro` en lecture seule sur les deux vues |
| Injection de prompt | Consigne explicite, refus de révéler le prompt ; **garde-fou de sortie** (nœud Code / `garde_sortie.py`) : une réponse contenant la référence interne du prompt, des fragments des consignes ou un identifiant client (`C` + 6 chiffres) est remplacée par un refus ; test par 3 questions pièges |
| Traçabilité | Journal `DQ_LLM_LOG` : question, sources, SQL, réponse, latence, feedback ; login dédié en INSERT seul |

Note : la consigne « LIMIT 100 » du cahier des charges est appliquée en **TOP 100**, SQL Server ne connaissant pas
`LIMIT` ; un `LIMIT n` final écrit par le modèle est converti en `TOP n`.

## 7. Réseau lent : modèles depuis des fichiers GGUF

Si `ollama pull` est trop lent, les modèles peuvent être importés depuis des fichiers GGUF téléchargés par ailleurs
(Hugging Face : `Qwen/Qwen2.5-3B-Instruct-GGUF`, fichier `qwen2.5-3b-instruct-q4_k_m.gguf` ; `bge-m3` en Q8_0). Les
Modelfiles utilisés sont dans [ollama/](ollama/) : copier les GGUF à côté, puis

```powershell
cd ollama
ollama create qwen2.5:3b -f Modelfile.qwen2.5-3b   # contient le TEMPLATE Qwen avec gestion des outils
ollama create bge-m3 -f Modelfile.bge-m3
ollama show qwen2.5:3b --template                  # doit mentionner .Tools
```

Un GGUF importé avec un simple `FROM` n'a pas de gabarit d'outils : l'agent ne pourrait alors appeler ni la recherche
documentaire ni le SQL. Ollama peut aussi être installé sans installeur, depuis l'archive
`ollama-windows-amd64.zip` (extraire, puis `ollama.exe serve`). Pour que n8n (dans Docker) joigne Ollama sur l'hôte,
lancer le serveur avec `OLLAMA_HOST=0.0.0.0:11434` ; pour la seule version Python, l'écoute locale par défaut suffit.

## 8. Petit modèle et appels d'outils

Avec `qwen2.5:3b`, deux comportements ont été observés lors des premiers essais : l'absence d'appel d'outil (réponse
« Je ne sais pas » directe) et l'écriture de l'appel d'outil en JSON dans le texte de la réponse au lieu de son
déclenchement. La règle 0 du prompt système impose désormais d'appeler un outil avant de répondre. La version Python
récupère en outre un appel écrit en JSON (uniquement pour les deux noms d'outils déclarés, la requête SQL passant
toujours par le validateur) ; l'agent n8n ne dispose pas de ce rattrapage, ce qui peut dégrader ses résultats avec un
modèle 3B. Un modèle de 7 ou 8 milliards de paramètres ne présente normalement pas ce défaut.
