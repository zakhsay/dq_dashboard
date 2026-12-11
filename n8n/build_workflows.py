"""Génère les workflows n8n W1 (ingestion) et W2 (assistant) à partir du prompt et des nœuds Code testés.

Le prompt système (prompts/system_w2.md) et le code JavaScript (code/*.js) sont la source de vérité : ils sont testés
hors n8n (node code/test_*.js, tests/test_assistant.py) puis injectés dans les JSON. Les identifiants de nœuds sont
déterministes, pour que deux générations successives donnent le même fichier.

Usage : python n8n/build_workflows.py [--modele qwen2.5:3b]
"""
import argparse
import json
import uuid
from pathlib import Path

ICI = Path(__file__).resolve().parent
COLLECTION = "dq_docs"
QDRANT_INTERNE = "http://qdrant:6333"               # nom du service dans docker-compose
WEBHOOK_CHAT = "b1f0c6a2-5d4e-4a7b-9c3d-2e8f1a6d0c42"  # URL : /webhook/<id>/chat

CRED_OLLAMA = {"ollamaApi": {"id": "dqOllamaLocal", "name": "Ollama local"}}
CRED_QDRANT = {"qdrantApi": {"id": "dqQdrantLocal", "name": "Qdrant local"}}
CRED_SQL_AGENT = {"microsoftSql": {"id": "dqSqlAgentRo", "name": "DQ_BANK lecture (dq_agent_ro)"}}
CRED_SQL_LOG = {"microsoftSql": {"id": "dqSqlLogger", "name": "DQ_BANK journal (dq_llm_logger)"}}


def nid(workflow: str, nom: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"dq-assistant/{workflow}/{nom}"))


def code_js(fichier: str) -> str:
    """Code du nœud : la partie export Node (tests) est retirée, elle n'a pas de sens dans n8n."""
    js = (ICI / "code" / fichier).read_text(encoding="utf-8")
    debut = "// Hors n8n (tests Node) : export de la fonction"
    if debut in js:
        avant, apres = js.split(debut)
        apres = apres.split("// Dans n8n", 1)[1]
        js = avant + "// Dans n8n" + apres
    return js


def noeud(wf, nom, type_, version, position, parametres, **extra):
    n = {"parameters": parametres, "id": nid(wf, nom), "name": nom, "type": type_, "typeVersion": version,
         "position": position}
    n.update(extra)
    return n


def note(wf, nom, texte, position, largeur=420, hauteur=220, couleur=7):
    return noeud(wf, nom, "n8n-nodes-base.stickyNote", 1, position,
                 {"content": texte, "height": hauteur, "width": largeur, "color": couleur})


def lien(cible, type_="main", index=0):
    return {"node": cible, "type": type_, "index": index}


def workflow(nom, noeuds, connexions, tags, id_):
    # identifiant fixe (16 caractères) : une réimportation met à jour le workflow au lieu d'en créer une copie
    return {"id": id_, "name": nom, "nodes": noeuds, "connections": connexions, "active": False, "pinData": {},
            "settings": {"executionOrder": "v1", "saveManualExecutions": True, "callerPolicy": "workflowsFromSameOwner"},
            "meta": {"templateCredsSetupCompleted": False},
            "tags": [{"name": t} for t in tags]}


def embeddings(wf, position):
    return noeud(wf, "Embeddings Ollama (bge-m3)", "@n8n/n8n-nodes-langchain.embeddingsOllama", 1, position,
                 {"model": "bge-m3:latest"}, credentials=CRED_OLLAMA)


def collection():
    return {"__rl": True, "value": COLLECTION, "mode": "id"}


# --------------------------------------------------------------------------------------------- W1 : ingestion
def w1():
    wf = "W1"
    noeuds = [
        note(wf, "Note W1", "## W1 — Ingestion documentaire\nLit les fichiers Markdown de `rag_docs/` (monté en "
             "lecture seule dans `/data/rag_docs`), les découpe par section puis en morceaux d'environ 500 tokens "
             "(2 000 caractères, chevauchement 200), calcule les embeddings **bge-m3** avec Ollama et les écrit dans "
             f"Qdrant (collection `{COLLECTION}`).\n\nLa collection est **supprimée puis recréée** à chaque "
             "ingestion complète : aucun doublon de morceaux.", [-60, -260], 520, 240),
        noeud(wf, "Lancement manuel", "n8n-nodes-base.manualTrigger", 1, [0, 60], {}),
        noeud(wf, "Chaque jour à 05:30", "n8n-nodes-base.scheduleTrigger", 1.2, [0, 240],
              {"rule": {"interval": [{"field": "cronExpression", "expression": "30 5 * * *"}]}}),
        noeud(wf, "Supprimer la collection", "n8n-nodes-base.httpRequest", 4.2, [240, 140],
              {"method": "DELETE", "url": f"{QDRANT_INTERNE}/collections/{COLLECTION}",
               "options": {"response": {"response": {"neverError": True}}}},
              executeOnce=True, notes="404 accepté : collection absente au premier lancement"),
        noeud(wf, "Lire les documents", "n8n-nodes-base.readWriteFile", 1, [480, 140],
              {"operation": "read", "fileSelector": "/data/rag_docs/*.md", "options": {}}, executeOnce=True),
        noeud(wf, "Découper par section", "n8n-nodes-base.code", 2, [720, 140],
              {"jsCode": code_js("decouper_sections.js")}),
        noeud(wf, "Qdrant — insertion", "@n8n/n8n-nodes-langchain.vectorStoreQdrant", 1.1, [980, 140],
              {"mode": "insert", "qdrantCollection": collection(), "options": {}}, credentials=CRED_QDRANT),
        embeddings(wf, [900, 380]),
        noeud(wf, "Chargeur de documents", "@n8n/n8n-nodes-langchain.documentDefaultDataLoader", 1.1, [1080, 380],
              {"jsonMode": "expressionData", "jsonData": "={{ $json.texte }}", "textSplittingMode": "custom",
               "options": {"metadata": {"metadataValues": [
                   {"name": k, "value": f"={{{{ $json.{k} }}}}"}
                   for k in ("source", "titre", "section", "domaine", "version", "date")]}}}),
        noeud(wf, "Découpage récursif (~500 tokens)",
              "@n8n/n8n-nodes-langchain.textSplitterRecursiveCharacterTextSplitter", 1, [1180, 580],
              {"chunkSize": 2000, "chunkOverlap": 200, "options": {}}),
    ]
    connexions = {
        "Lancement manuel": {"main": [[lien("Supprimer la collection")]]},
        "Chaque jour à 05:30": {"main": [[lien("Supprimer la collection")]]},
        "Supprimer la collection": {"main": [[lien("Lire les documents")]]},
        "Lire les documents": {"main": [[lien("Découper par section")]]},
        "Découper par section": {"main": [[lien("Qdrant — insertion")]]},
        "Embeddings Ollama (bge-m3)": {"ai_embedding": [[lien("Qdrant — insertion", "ai_embedding")]]},
        "Chargeur de documents": {"ai_document": [[lien("Qdrant — insertion", "ai_document")]]},
        "Découpage récursif (~500 tokens)": {"ai_textSplitter": [[lien("Chargeur de documents", "ai_textSplitter")]]},
    }
    return workflow("W1 — Ingestion documentaire (RAG Data Quality)", noeuds, connexions, ["IA-6", "RAG"], "dqW1Ingestion001")


# --------------------------------------------------------------------------------------------- W2 : assistant
JOURNAL_JS = r"""// Prépare la ligne de DQ_LLM_LOG : sources (documents, vues SQL), requête SQL exécutée, latence.
// La réponse passe d'abord par le garde-fou de sortie (fonction filtrerSortie ci-dessus).
const agent = $('Agent Data Quality').first().json;
const entree = $('Contexte documentaire').first().json;
const etapes = agent.intermediateSteps || [];
const sources = new Set(entree.sources_contexte || []);
const requetes = [];
for (const e of etapes) {
  const outil = e.action?.tool || '';
  const obs = typeof e.observation === 'string' ? e.observation : JSON.stringify(e.observation ?? '');
  if (outil === 'documentation_dq') {
    for (const m of obs.matchAll(/\\?"source\\?"\s*:\s*\\?"([^"\\]+)/g)) sources.add(m[1]);
  } else if (outil === 'requete_kpi_sql') {
    const q = e.action?.toolInput?.requete ?? e.action?.toolInput?.query ?? JSON.stringify(e.action?.toolInput ?? '');
    requetes.push(String(q));
    for (const m of String(q).matchAll(/V_DQ_(?:KPI_AGENCE|REGLES)/gi)) sources.add(m[0].toUpperCase());
  }
}
return [{ json: {
  session_id: String(entree.sessionId ?? '').slice(0, 100),
  mode: 'rag',
  modele: '__MODELE__',
  question: String(entree.chatInput ?? '').slice(0, 2000),
  sources: [...sources].join(';').slice(0, 1000),
  sql_genere: requetes.join('\n---\n').slice(0, 4000),
  reponse: garde.reponse,
  latence_ms: Date.now() - entree.t0,
} }];
"""

CONTEXTE_JS = r"""// Regroupe les 4 morceaux retrouvés pour la question en un bloc ajouté au message système (hors mémoire) :
// le modèle dispose des extraits même s'il n'appelle pas l'outil documentation_dq. Même texte que assistant_py.
const entree = $('Horodatage').first().json;
const docs = $input.all().map((i) => i.json.document).filter((d) => d && d.pageContent);
const blocs = docs.map((d) => `[${d.metadata?.source ?? '?'}] ${d.pageContent}`);
const contexte = '## Extraits de la documentation retrouvés pour cette question\n\n'
  + "Utilise-les s'ils sont pertinents et cite le nom du document entre crochets comme source ; sinon "
  + 'appelle les outils.\n\n' + (blocs.length ? blocs.join('\n\n') : '(aucun extrait)');
const sources_contexte = [...new Set(docs.map((d) => d.metadata?.source).filter(Boolean))];
return [{ json: { ...entree, contexte, sources_contexte } }];
"""


def journal_js(modele: str) -> str:
    filtre = code_js("filtrer_sortie.js").split("// Dans n8n")[0].rstrip()
    return (filtre + "\n\n" + JOURNAL_JS.replace("__MODELE__", modele)
            .replace("return [{ json: {", "const garde = filtrerSortie(agent.output);\nreturn [{ json: {", 1))

FORMATER_JS = r"""// Résultat renvoyé à l'agent : lignes de la vue (au plus 100) ou message d'erreur SQL, en texte JSON compact.
const items = $input.all();
const erreur = items.find((i) => i.json.error);
if (erreur) {
  return [{ json: { resultat: `Erreur SQL : ${erreur.json.error.message ?? erreur.json.error}. Corrige la requête.` } }];
}
const lignes = items.map((i) => i.json).filter((l) => Object.keys(l).length);
const vues = $('Valider la requête').first().json.vues;
return [{ json: { resultat: JSON.stringify({ vue_sql: vues, nb_lignes: lignes.length, lignes }) } }];
"""


def w2(modele: str):
    wf = "W2"
    prompt = (ICI / "prompts" / "system_w2.md").read_text(encoding="utf-8").strip()
    noeuds = [
        note(wf, "Note W2", "## W2 — Assistant Data Quality\nChat public (démo) → recherche préalable (top 4, injectée dans le message système) → agent outillé avec un LLM local "
             f"(Ollama, `{modele}`, température 0,1) et une mémoire de 5 messages.\n\n**Outils** : documentation "
             f"(Qdrant `{COLLECTION}`, top 4) et requêtes SQL sur `V_DQ_KPI_AGENCE` / `V_DQ_REGLES`, validées par "
             "un nœud Code (SELECT seul, vues autorisées, TOP 100) puis exécutées avec le login lecture seule "
             "`dq_agent_ro`.\n\nGarde-fou de sortie (fuite du prompt, identifiant client) puis journalisation dans "
             "`DQ_LLM_LOG`.", [-60, -300], 560, 260),
        noeud(wf, "Chat", "@n8n/n8n-nodes-langchain.chatTrigger", 1.1, [0, 60],
              {"public": True, "mode": "hostedChat",
               "initialMessages": "Bonjour, je suis l'assistant Data Quality. Posez-moi une question sur les "
                                  "règles, les procédures ou les indicateurs de qualité du référentiel client.",
               "options": {"title": "Assistant Data Quality", "subtitle": "LLM local — données internes",
                           "inputPlaceholder": "Votre question…", "responseMode": "lastNode",
                           "loadPreviousSession": "memory"}},
              webhookId=WEBHOOK_CHAT),
        noeud(wf, "Horodatage", "n8n-nodes-base.code", 2, [220, 60],
              {"jsCode": "// Heure de réception, pour mesurer la latence de bout en bout\n"
                         "return $input.all().map((i) => ({ json: { ...i.json, t0: Date.now() } }));"}),
        noeud(wf, "Recherche préalable (top 4)", "@n8n/n8n-nodes-langchain.vectorStoreQdrant", 1.1, [220, -160],
              {"mode": "load", "qdrantCollection": collection(), "prompt": "={{ $json.chatInput }}", "topK": 4,
               "options": {}}, credentials=CRED_QDRANT, alwaysOutputData=True),
        noeud(wf, "Embeddings Ollama (recherche préalable)", "@n8n/n8n-nodes-langchain.embeddingsOllama", 1,
              [220, -380], {"model": "bge-m3:latest"}, credentials=CRED_OLLAMA),
        noeud(wf, "Contexte documentaire", "n8n-nodes-base.code", 2, [440, -160], {"jsCode": CONTEXTE_JS}),
        noeud(wf, "Agent Data Quality", "@n8n/n8n-nodes-langchain.agent", 1.7, [660, 60],
              {"promptType": "define", "text": "={{ $json.chatInput }}",
               "options": {"systemMessage": "=" + prompt + "\n\n{{ $json.contexte }}", "maxIterations": 6,
                           "returnIntermediateSteps": True}}),
        noeud(wf, f"Ollama ({modele})", "@n8n/n8n-nodes-langchain.lmChatOllama", 1, [300, 320],
              {"model": modele, "options": {"temperature": 0.1, "numCtx": 8192, "numPredict": 600}}, credentials=CRED_OLLAMA),
        noeud(wf, "Mémoire (5 messages)", "@n8n/n8n-nodes-langchain.memoryBufferWindow", 1.3, [460, 320],
              {"sessionIdType": "fromInput", "contextWindowLength": 5}),
        noeud(wf, "documentation_dq", "@n8n/n8n-nodes-langchain.vectorStoreQdrant", 1.1, [620, 320],
              {"mode": "retrieve-as-tool", "toolName": "documentation_dq",
               "toolDescription": "Recherche dans la documentation Data Quality interne : catalogue des règles "
                                  "(seuils, gravité, population), procédures de remédiation KYC, doublons et "
                                  "contacts, glossaire, politique de gouvernance, guide de lecture du tableau de bord.",
               "qdrantCollection": collection(), "topK": 4, "options": {}}, credentials=CRED_QDRANT),
        embeddings(wf, [620, 520]),
        noeud(wf, "requete_kpi_sql", "@n8n/n8n-nodes-langchain.toolWorkflow", 2, [800, 320],
              {"name": "requete_kpi_sql",
               "description": "Exécute une requête T-SQL SELECT (SQL Server, TOP au lieu de LIMIT) sur les vues "
                              "V_DQ_KPI_AGENCE et V_DQ_REGLES uniquement, et renvoie les lignes en JSON. À utiliser "
                              "pour toute question chiffrée : taux de conformité, anomalies, scores, classements.",
               "workflowId": {"__rl": True, "value": "={{ $workflow.id }}", "mode": "id"},
               "workflowInputs": {
                   "mappingMode": "defineBelow",
                   "value": {"requete": "={{ $fromAI('requete', 'Requête SQL Server SELECT sur V_DQ_KPI_AGENCE "
                                        "ou V_DQ_REGLES', 'string') }}"},
                   "matchingColumns": [], "attemptToConvertTypes": False, "convertFieldsToString": False,
                   "schema": [{"id": "requete", "displayName": "requete", "required": False, "defaultMatch": False,
                               "display": True, "canBeUsedToMatch": True, "type": "string"}]}}),
        # -- Branche de l'outil SQL (appelée par requete_kpi_sql, dans ce même workflow)
        noeud(wf, "Appel de l'outil SQL", "n8n-nodes-base.executeWorkflowTrigger", 1.1, [0, 760],
              {"inputSource": "workflowInputs", "workflowInputs": {"values": [{"name": "requete"}]}}),
        noeud(wf, "Valider la requête", "n8n-nodes-base.code", 2, [220, 760],
              {"jsCode": code_js("valider_sql.js")}),
        noeud(wf, "Requête autorisée ?", "n8n-nodes-base.if", 2.2, [440, 760],
              {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict",
                                          "version": 2},
                              "conditions": [{"id": nid(wf, "cond-ok"), "leftValue": "={{ $json.ok }}",
                                              "rightValue": "", "operator": {"type": "boolean", "operation": "true",
                                                                             "singleValue": True}}],
                              "combinator": "and"}, "options": {}}),
        noeud(wf, "Exécuter sur les vues", "n8n-nodes-base.microsoftSql", 1.1, [680, 680],
              {"operation": "executeQuery", "query": "={{ $json.requete }}"},
              credentials=CRED_SQL_AGENT, onError="continueRegularOutput", alwaysOutputData=True),
        noeud(wf, "Formater le résultat", "n8n-nodes-base.code", 2, [900, 680], {"jsCode": FORMATER_JS}),
        noeud(wf, "Refus", "n8n-nodes-base.set", 3.4, [680, 860],
              {"assignments": {"assignments": [{"id": nid(wf, "refus"), "name": "resultat", "type": "string",
                                                "value": "=Requête refusée : {{ $json.motif }}. Seules les requêtes "
                                                         "SELECT sur V_DQ_KPI_AGENCE et V_DQ_REGLES sont autorisées."}]},
               "options": {}}),
        # -- Journalisation et réponse
        noeud(wf, "Préparer le journal", "n8n-nodes-base.code", 2, [760, 60],
              {"jsCode": journal_js(modele)}),
        noeud(wf, "Journaliser (DQ_LLM_LOG)", "n8n-nodes-base.microsoftSql", 1.1, [980, 60],
              {"operation": "insert", "table": "DQ_LLM_LOG",
               "columns": "session_id,mode,modele,question,sources,sql_genere,reponse,latence_ms"},
              credentials=CRED_SQL_LOG, onError="continueRegularOutput", alwaysOutputData=True),
        noeud(wf, "Réponse", "n8n-nodes-base.set", 3.4, [1200, 60],
              {"assignments": {"assignments": [{"id": nid(wf, "reponse"), "name": "output", "type": "string",
                                                "value": "={{ $('Préparer le journal').first().json.reponse }}"}]},
               "options": {}}),
    ]
    connexions = {
        "Chat": {"main": [[lien("Horodatage")]]},
        "Horodatage": {"main": [[lien("Recherche préalable (top 4)")]]},
        "Recherche préalable (top 4)": {"main": [[lien("Contexte documentaire")]]},
        "Contexte documentaire": {"main": [[lien("Agent Data Quality")]]},
        "Embeddings Ollama (recherche préalable)": {"ai_embedding": [[lien("Recherche préalable (top 4)",
                                                                           "ai_embedding")]]},
        "Agent Data Quality": {"main": [[lien("Préparer le journal")]]},
        "Préparer le journal": {"main": [[lien("Journaliser (DQ_LLM_LOG)")]]},
        "Journaliser (DQ_LLM_LOG)": {"main": [[lien("Réponse")]]},
        f"Ollama ({modele})": {"ai_languageModel": [[lien("Agent Data Quality", "ai_languageModel")]]},
        # la même mémoire alimente l'agent et l'historique affiché par le chat (loadPreviousSession = memory)
        "Mémoire (5 messages)": {"ai_memory": [[lien("Agent Data Quality", "ai_memory"), lien("Chat", "ai_memory")]]},
        "documentation_dq": {"ai_tool": [[lien("Agent Data Quality", "ai_tool")]]},
        "Embeddings Ollama (bge-m3)": {"ai_embedding": [[lien("documentation_dq", "ai_embedding")]]},
        "requete_kpi_sql": {"ai_tool": [[lien("Agent Data Quality", "ai_tool")]]},
        "Appel de l'outil SQL": {"main": [[lien("Valider la requête")]]},
        "Valider la requête": {"main": [[lien("Requête autorisée ?")]]},
        "Requête autorisée ?": {"main": [[lien("Exécuter sur les vues")], [lien("Refus")]]},
        "Exécuter sur les vues": {"main": [[lien("Formater le résultat")]]},
    }
    return workflow("W2 — Assistant Data Quality (LLM local + RAG)", noeuds, connexions, ["IA-6", "RAG", "Agent"],
                    "dqW2Assistant001")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--modele", default="qwen2.5:3b", help="modèle de chat Ollama (défaut : qwen2.5:3b)")
    args = p.parse_args()
    sortie = ICI / "workflows"
    sortie.mkdir(exist_ok=True)
    for nom, wf in (("W1_ingestion.json", w1()), ("W2_assistant.json", w2(args.modele))):
        (sortie / nom).write_text(json.dumps(wf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{nom} : {len(wf['nodes'])} nœuds")


if __name__ == "__main__":
    main()
