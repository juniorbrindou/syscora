# ============================================================
# start-dev.ps1 - Lance Syscora en developpement local
# Backend  : http://localhost:8501
# Frontend : http://localhost:8502
# ============================================================

$Root        = $PSScriptRoot
$BackendDir  = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$VenvDir     = Join-Path $BackendDir ".venv"
$VenvPython  = Join-Path $VenvDir "Scripts\python.exe"

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "       SYSCORA -- Demarrage local           " -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# -- 1. Venv Python ------------------------------------------------------------
if (-not (Test-Path $VenvPython)) {
    Write-Host "[Backend] Creation de l'environnement virtuel..." -ForegroundColor Yellow
    python -m venv $VenvDir
}

Write-Host "[Backend] Installation des dependances..." -ForegroundColor Yellow
& $VenvPython -m pip install -q -r (Join-Path $BackendDir "requirements.txt")

# -- 2. Frontend deps ----------------------------------------------------------
if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[Frontend] Installation npm..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    npm install
    Pop-Location
}

# -- 3. Lancement en fenetres separees ----------------------------------------
Write-Host ""
Write-Host "[Backend]  -> http://localhost:8501" -ForegroundColor Green
Write-Host "[Frontend] -> http://localhost:8502" -ForegroundColor Green
Write-Host ""
Write-Host "Fermez les fenetres PowerShell separees pour arreter les serveurs." -ForegroundColor DarkGray
Write-Host ""

# Backend : fenetre separee avec titre
$backendScript = "Set-Location `"$BackendDir`"; `$host.UI.RawUI.WindowTitle = 'SYSCORA - Backend :8501'; & `"$VenvPython`" -m uvicorn main:app --host 0.0.0.0 --port 8501 --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendScript -WindowStyle Normal

# Frontend : fenetre separee avec titre
$frontendScript = "Set-Location `"$FrontendDir`"; `$host.UI.RawUI.WindowTitle = 'SYSCORA - Frontend :4200'; npm run start"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $frontendScript -WindowStyle Normal

Write-Host "Les deux serveurs sont lances dans des fenetres separees." -ForegroundColor Cyan
Write-Host ""
