"""Client minimal de l'API Ollama locale (aucun appel réseau hors de la machine)."""
import requests

from .config import MAX_TOKENS, OLLAMA_URL


def embed(textes: list[str], modele: str) -> list[list[float]]:
    r = requests.post(f"{OLLAMA_URL}/api/embed", json={"model": modele, "input": textes}, timeout=600)
    r.raise_for_status()
    return r.json()["embeddings"]


def chat(messages: list[dict], modele: str, temperature: float, outils: list[dict] | None = None) -> dict:
    corps = {"model": modele, "messages": messages, "stream": False,
             "options": {"temperature": temperature, "num_ctx": 8192, "num_predict": MAX_TOKENS}}
    if outils:
        corps["tools"] = outils
    r = requests.post(f"{OLLAMA_URL}/api/chat", json=corps, timeout=900)
    r.raise_for_status()
    return r.json()["message"]
