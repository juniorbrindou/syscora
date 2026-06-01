# ============================================================
# start-dev.ps1 — Lance Syscora en développement local
# Backend  : http://localhost:8501
# Frontend : http://localhost:8502
# ============================================================

$Root = $PSScriptRoot
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$VenvDir = Join-Path $BackendDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

Write-Host ""
Write-Host "╔══════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║        SYSCORA — Démarrage local         ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# ── 1. Venv Python ────────────────────────────────────────────────────────────
if (-not (Test-Path $VenvPython)) {
    Write-Host "[Backend] Création de l'environnement virtuel..." -ForegroundColor Yellow
    python -m venv $VenvDir
}

Write-Host "[Backend] Installation des dépendances..." -ForegroundColor Yellow
& $VenvPython -m pip install -q -r (Join-Path $BackendDir "requirements.txt")

# ── 2. Frontend deps ───────────────────────────────────────────────────────────
if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[Frontend] Installation npm..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    npm install
    Pop-Location
}

# ── 3. Lancement en parallèle ─────────────────────────────────────────────────
Write-Host ""
Write-Host "[Backend]  → http://localhost:8501" -ForegroundColor Green
Write-Host "[Frontend] → http://localhost:8502" -ForegroundColor Green
Write-Host ""
Write-Host "Appuyez sur Ctrl+C pour arrêter les deux serveurs." -ForegroundColor DarkGray
Write-Host ""

$backendCmd = "& '$VenvPython' -m uvicorn main:app --host 0.0.0.0 --port 8501 --reload"
$frontendCmd = "npm run start"

# Ouvre deux fenêtres PowerShell séparées
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$BackendDir'; $backendCmd" -WindowStyle Normal
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$FrontendDir'; $frontendCmd"

Write-Host "Les deux serveurs sont lancés dans des fenêtres séparées." -ForegroundColor Cyan
