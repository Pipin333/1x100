param(
    [string]$HostAddress = "127.0.0.1",
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
if (-not $env:AGUILA_ENV -and $HostAddress -eq "127.0.0.1") { $env:AGUILA_ENV = "development" }
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$VenvUvicorn = Join-Path $RepoRoot ".venv\Scripts\uvicorn.exe"
if (-not (Test-Path $VenvUvicorn)) {
    Write-Error "No se encontró .venv\Scripts\uvicorn.exe. Crea el entorno virtual e instala requirements-core.txt."
}

New-Item -ItemType Directory -Force -Path "data\evidence" | Out-Null

Write-Host "Levantando Águila 2.0 API Core en http://${HostAddress}:${Port}..."
& $VenvUvicorn "aguila.backend.app:create_app" --factory --host $HostAddress --port $Port
