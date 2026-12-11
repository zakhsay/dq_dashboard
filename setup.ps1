# Installation de l'assistant Data Quality (module IA-6) sous Windows.
#   powershell -ExecutionPolicy Bypass -File setup.ps1 [-Model qwen2.5:7b] [-OllamaDocker]
param(
    [string]$Model = "",          # modèle de chat imposé ; sinon choisi selon la RAM
    [switch]$OllamaDocker         # Ollama dans Docker (profil « ollama ») au lieu de l'installation Windows
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# 1. Fichier .env (clé de chiffrement n8n générée si absente)
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    $key = -join ((1..32) | ForEach-Object { "{0:x}" -f (Get-Random -Maximum 16) })
    (Get-Content .env) -replace '^N8N_ENCRYPTION_KEY=$', "N8N_ENCRYPTION_KEY=$key" | Set-Content .env -Encoding utf8
    Write-Host ".env créé (compléter les mots de passe SQL)"
}

# 2. Choix du modèle selon la mémoire disponible
$ramGo = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
if (-not $Model) {
    $Model = if ($ramGo -ge 16) { "llama3.1:8b" } elseif ($ramGo -ge 12) { "qwen2.5:7b" } else { "qwen2.5:3b" }
}
Write-Host "RAM : $ramGo Go -> modèle de chat : $Model ; embeddings : bge-m3"
(Get-Content .env) -replace '^OLLAMA_CHAT_MODEL=.*', "OLLAMA_CHAT_MODEL=$Model" | Set-Content .env -Encoding utf8

# 3. Conteneurs
if ($OllamaDocker) {
    (Get-Content .env) -replace '^OLLAMA_BASE_URL=.*', "OLLAMA_BASE_URL=http://ollama:11434" | Set-Content .env -Encoding utf8
    docker compose --profile ollama up -d
    $ollama = { param($a) docker compose exec ollama ollama @a }
} else {
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        throw "Ollama introuvable : installer avec « winget install Ollama.Ollama » ou relancer avec -OllamaDocker"
    }
    docker compose up -d
    $ollama = { param($a) ollama @a }
}

# 4. Modèles
& $ollama @("pull", $Model)
& $ollama @("pull", "bge-m3")

Write-Host "`nn8n    : http://localhost:5678"
Write-Host "Qdrant : http://localhost:6333/dashboard"
Write-Host "Étapes suivantes : README_IA6.md (vues SQL, credentials n8n, import des workflows)"
