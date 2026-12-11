#!/usr/bin/env bash
# Installation de l'assistant Data Quality (module IA-6) sous Linux / macOS.
#   ./setup.sh [modele]          ex. ./setup.sh qwen2.5:7b
# Ollama est lancé dans Docker (profil « ollama ») si la commande ollama est absente de l'hôte.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f .env ]; then
  cp .env.example .env
  key=$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')
  sed -i.bak "s/^N8N_ENCRYPTION_KEY=$/N8N_ENCRYPTION_KEY=$key/" .env && rm -f .env.bak
  echo ".env créé (compléter les mots de passe SQL)"
fi

ram_go=$(awk '/MemTotal/ {printf "%d", $2/1024/1024}' /proc/meminfo 2>/dev/null || sysctl -n hw.memsize | awk '{printf "%d", $1/1073741824}')
model=${1:-}
if [ -z "$model" ]; then
  if [ "$ram_go" -ge 16 ]; then model=llama3.1:8b; elif [ "$ram_go" -ge 12 ]; then model=qwen2.5:7b; else model=qwen2.5:3b; fi
fi
echo "RAM : ${ram_go} Go -> modèle de chat : $model ; embeddings : bge-m3"
sed -i.bak "s/^OLLAMA_CHAT_MODEL=.*/OLLAMA_CHAT_MODEL=$model/" .env && rm -f .env.bak

if command -v ollama >/dev/null; then
  docker compose up -d
  ollama pull "$model"; ollama pull bge-m3
else
  sed -i.bak "s#^OLLAMA_BASE_URL=.*#OLLAMA_BASE_URL=http://ollama:11434#" .env && rm -f .env.bak
  docker compose --profile ollama up -d
  docker compose exec ollama ollama pull "$model"
  docker compose exec ollama ollama pull bge-m3
fi

echo; echo "n8n    : http://localhost:5678"; echo "Qdrant : http://localhost:6333/dashboard"
echo "Étapes suivantes : README_IA6.md (vues SQL, credentials n8n, import des workflows)"
