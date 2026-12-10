#==============================================================
#  DataPilot AI - one-click start script
#  Starts Ollama (powers the AI Copilot) + the DataPilot
#  backend, waits until they are healthy, opens the browser.
#
#  Run:  right-click  ->  Run with PowerShell
#        (or double-click  Start DataPilot.bat)
#
#  Safe to run any number of times: anything already
#  running is reused, nothing gets restarted.
#==============================================================
param(
    [switch]$NoBrowser,      # don't open the browser (used by automated checks)
    [int]$WaitSeconds = 90   # how long to wait for the backend to boot
)

$ErrorActionPreference = 'Continue'
$root      = $PSScriptRoot
$ollamaExe = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
$logDir    = Join-Path $env:TEMP 'datapilot-logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Test-Port([int]$port) {
    return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}

Write-Host ""
Write-Host "  DataPilot AI - starting..." -ForegroundColor Cyan
Write-Host ""

#--------------------------------------------------------------
# 1/3  Ollama (powers the AI Copilot)
#--------------------------------------------------------------
if (Test-Port 11434) {
    Write-Host "  [1/3] Ollama  : already running (11434)" -ForegroundColor Green
} elseif (-not (Test-Path $ollamaExe)) {
    Write-Host "  [1/3] Ollama  : NOT FOUND at $ollamaExe" -ForegroundColor Red
    Write-Host "                  Copilot will be offline. Install: https://ollama.com" -ForegroundColor Red
} else {
    Start-Process -FilePath $ollamaExe -ArgumentList 'serve' -WindowStyle Hidden
    Write-Host "  [1/3] Ollama  : starting..." -ForegroundColor Yellow
    $ok = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        if (Test-Port 11434) { $ok = $true; break }
    }
    if ($ok) { Write-Host "  [1/3] Ollama  : UP" -ForegroundColor Green }
    else      { Write-Host "  [1/3] Ollama  : not up after 30s (Copilot may fail)" -ForegroundColor Red }
}

#--------------------------------------------------------------
# 2/3  DataPilot backend
#--------------------------------------------------------------
if (Test-Port 8000) {
    Write-Host "  [2/3] Backend : already running (8000)" -ForegroundColor Green
} else {
    $outLog = Join-Path $logDir 'backend_out.log'
    $errLog = Join-Path $logDir 'backend_err.log'
    Remove-Item $outLog, $errLog -ErrorAction SilentlyContinue
    Start-Process -FilePath 'python' -ArgumentList '-m', 'backend.main' `
        -WorkingDirectory $root -WindowStyle Hidden `
        -RedirectStandardOutput $outLog -RedirectStandardError $errLog
    Write-Host "  [2/3] Backend : starting (logs: $logDir)..." -ForegroundColor Yellow
    $ok = $false
    for ($i = 0; $i -lt $WaitSeconds; $i++) {
        Start-Sleep -Seconds 1
        try {
            $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 2
            if ($r.StatusCode -eq 200) { $ok = $true; break }
        } catch { }
    }
    if ($ok) {
        Write-Host "  [2/3] Backend : UP (health 200 after $($i + 1)s)" -ForegroundColor Green
    } else {
        Write-Host "  [2/3] Backend : FAILED within ${WaitSeconds}s - check $errLog" -ForegroundColor Red
    }
}

#--------------------------------------------------------------
# 3/3  Browser + demo checklist
#--------------------------------------------------------------
if ($NoBrowser) {
    Write-Host "  [3/3] Browser : skipped (-NoBrowser)" -ForegroundColor Gray
} else {
    Start-Process 'http://127.0.0.1:8000'
    Write-Host "  [3/3] Browser : opened http://127.0.0.1:8000" -ForegroundColor Green
}

$backendPid = (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess
$ollamaPid  = (Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess

Write-Host ""
Write-Host "  DEMO CHECKLIST" -ForegroundColor Cyan
Write-Host "    1. Press Ctrl+F5 once if anything looks stale"
Write-Host "    2. Data    -> load the Iris sample -> Overview/Quality/EDA fill in"
Write-Host "    3. Copilot -> send ONE warm-up question now; the first answer takes"
Write-Host "       ~60-90s (model loading), later answers are fast"
Write-Host "    4. Compare -> model list + problem-type detection work"
Write-Host ""
Write-Host "  STOP later:" -ForegroundColor DarkGray
if ($ollamaPid)  { Write-Host "    Ollama  : taskkill /PID $ollamaPid /T /F" -ForegroundColor DarkGray }
if ($backendPid) { Write-Host "    Backend : taskkill /PID $backendPid /T /F" -ForegroundColor DarkGray }
Write-Host ""
