"""Paramètres de l'assistant (fichier .env à la racine, puis variables d'environnement)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _env() -> dict:
    fichier = ROOT / ".env"
    valeurs = {}
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8-sig").splitlines():
            if "=" in ligne and not ligne.lstrip().startswith("#"):
                k, v = ligne.split("=", 1)
                valeurs[k.strip()] = v.strip()
    valeurs.update({k: v for k, v in os.environ.items() if k in valeurs or k.startswith(("OLLAMA_", "QDRANT_", "DQ_"))})
    return valeurs


ENV = _env()
OLLAMA_URL = ENV.get("OLLAMA_HOST_URL", "http://localhost:11434")      # vu depuis l'hôte (et non depuis Docker)
CHAT_MODEL = ENV.get("OLLAMA_CHAT_MODEL", "qwen2.5:3b")
EMBED_MODEL = ENV.get("OLLAMA_EMBED_MODEL", "bge-m3")
COLLECTION = ENV.get("QDRANT_COLLECTION", "dq_docs")
# Qdrant serveur si QDRANT_URL répond, sinon Qdrant en mode local (fichiers, sans Docker)
QDRANT_URL = ENV.get("QDRANT_URL", "http://localhost:6333")
QDRANT_LOCAL = ROOT / "assistant_py" / "qdrant_local"
TOP_K = 4
TEMPERATURE = 0.1
MAX_TOKENS = 600          # longueur maximale d'une réponse (réponses concises, latence bornée)
MEMOIRE_MESSAGES = 5
CHUNK_SIZE, CHUNK_OVERLAP = 2000, 200       # caractères, soit ~500 / 50 tokens
PROMPT_SYSTEME = (ROOT / "n8n" / "prompts" / "system_w2.md").read_text(encoding="utf-8").strip()
