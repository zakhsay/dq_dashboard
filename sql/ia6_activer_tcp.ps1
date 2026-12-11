# Rend une instance SQL Server joignable depuis n8n (conteneur Docker) : TCP sur un port fixe + authentification mixte.
# LocalDB n'accepte pas les connexions TCP : la base DQ_BANK doit être hébergée sur une instance Express ou Developer.
#
# À exécuter dans un PowerShell administrateur :
#   powershell -ExecutionPolicy Bypass -File sql\ia6_activer_tcp.ps1 -Instance SQLEXPRESS -Port 1433
# Puis :
#   1. config/config.yaml : database.mssql.server = ".\SQLEXPRESS"
#   2. python scripts/simulate_history.py --clients 20000 --end <date> --months 13 --export   (ou copie de DQ_BANK)
#   3. python scripts/ia6_setup_sql.py --server .\SQLEXPRESS
param(
    [string]$Instance = "SQLEXPRESS",
    [int]$Port = 1433
)
$ErrorActionPreference = "Stop"
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Ce script doit être exécuté en administrateur."
}

$racine = "HKLM:\SOFTWARE\Microsoft\Microsoft SQL Server"
$id = (Get-ItemProperty "$racine\Instance Names\SQL").$Instance
if (-not $id) { throw "Instance $Instance introuvable." }
$reseau = "$racine\$id\MSSQLServer\SuperSocketNetLib\Tcp"

# 1. TCP activé, port fixe sur toutes les adresses (IPAll), ports dynamiques désactivés
Set-ItemProperty $reseau -Name Enabled -Value 1
Set-ItemProperty "$reseau\IPAll" -Name TcpPort -Value "$Port"
Set-ItemProperty "$reseau\IPAll" -Name TcpDynamicPorts -Value ""

# 2. Authentification mixte (Windows + SQL), nécessaire aux logins dq_agent_ro et dq_llm_logger
Set-ItemProperty "$racine\$id\MSSQLServer" -Name LoginMode -Value 2

# 3. Pare-feu : port ouvert pour le réseau virtuel de Docker / WSL uniquement (pas pour le réseau local)
$regle = "SQL Server $Instance (n8n Docker)"
if (-not (Get-NetFirewallRule -DisplayName $regle -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName $regle -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow `
        -InterfaceAlias "vEthernet (WSL*)" | Out-Null
}

# 4. Redémarrage de l'instance
Restart-Service "MSSQL`$$Instance" -Force
Write-Host "Instance $Instance : TCP $Port activé, authentification mixte. Depuis n8n : host.docker.internal,$Port"
