#==============================================================
#  DataPilot AI - one-click start script (WSL-backed)
#
#  Runs Ollama + the DataPilot backend inside WSL (Ubuntu-24.04),
#  because native Windows Python is blocked here by Smart App
#  Control for the ML library DLLs. Both are reachable from
#  Windows at the same localhost ports via WSL2 port-forwarding.
#
#  Each service is launched as its own hidden wsl.exe process that
#  stays attached (via `exec`, so it IS the process, not a child of
#  a throwaway shell). This matters: WSL2 tears its whole VM down a
#  few seconds after the last wsl.exe process detaches, which kills
#  anything started with `nohup ... & disown` even though that
#  pattern survives fine on a real Linux box. Keeping one wsl.exe
#  attached per service keeps the VM (and the service) alive.
#
#  Run:  right-click -> Run with PowerShell
#        (or double-click  Start DataPilot.bat)
#
#  Start:        .\start_project.ps1
#  Stop both:    .\start_project.ps1 -Stop
#  Safe to run any number of times: anything already
#  running is reused, nothing gets restarted.
#==============================================================
param(
    [switch]$NoBrowser,       # don't open the browser (used by automated checks)
    [switch]$Stop,            # stop Ollama + backend, then exit
    [string]$Distro = 'Ubuntu-24.04',
    [int]$WaitSeconds = 150  # how long to wait for the backend to boot (cold WSL + cold sklearn/pandas import can take a while)
)

$ErrorActionPreference = 'Continue'
$root = $PSScriptRoot
$logDir = Join-Path $env:TEMP 'datapilot-logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function ToWslPath([string]$winPath) {
    $drive = $winPath.Substring(0, 1).ToLower()
    $rest = $winPath.Substring(2) -replace '\\', '/'
    return "/mnt/$drive$rest"
}
$wslRoot = ToWslPath $root

function Test-Port([int]$port) {
    try {
        Invoke-WebRequest -Uri "http://localhost:$port" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop | Out-Null
        return $true
    } catch {
        # Any HTTP response (even an error status) means something is listening;
        # a timeout/connection-refused means nothing is.
        return $_.Exception.Response -ne $null
    }
}

# Find the hidden wsl.exe process we started for a given service, by command line.
function Get-WslServiceProcess([string]$match) {
    Get-CimInstance Win32_Process -Filter "Name='wsl.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like "*$match*" }
}

#--------------------------------------------------------------
# -Stop : tear down both services and exit
#--------------------------------------------------------------
if ($Stop) {
    Write-Host "  Stopping backend and Ollama..." -ForegroundColor Cyan
    Get-WslServiceProcess 'uvicorn backend.main' | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Get-WslServiceProcess 'ollama serve' | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    # Belt-and-suspenders: in case anything got left running inside WSL directly.
    wsl -d $Distro -- bash -lc "pkill -f 'uvicorn backend.main' 2>/dev/null; pkill -f 'ollama serve' 2>/dev/null; true"
    Write-Host "  Stopped." -ForegroundColor Green
    exit 0
}

Write-Host ""
Write-Host "  DataPilot AI - starting..." -ForegroundColor Cyan
Write-Host ""

#--------------------------------------------------------------
# 0/3  Make sure the WSL VM itself is up before timing anything else.
#      A cold WSL VM boot (after it idled out) can take 10-20s on its
#      own; doing it here as its own visible step keeps that cost out
#      of the Ollama/backend poll windows below, which were timing
#      out while they were actually just waiting on this.
#--------------------------------------------------------------
$sw = [System.Diagnostics.Stopwatch]::StartNew()
wsl -d $Distro -- true 2>$null
$sw.Stop()
if ($sw.Elapsed.TotalSeconds -gt 3) {
    Write-Host "  [0/3] WSL     : cold boot took $([int]$sw.Elapsed.TotalSeconds)s" -ForegroundColor Yellow
}

#--------------------------------------------------------------
# 1/3  Ollama (powers the AI Copilot), inside WSL
#--------------------------------------------------------------
if (Test-Port 11434) {
    Write-Host "  [1/3] Ollama  : already running (11434)" -ForegroundColor Green
} else {
    $ollamaOut = Join-Path $logDir 'ollama_out.log'
    $ollamaErr = Join-Path $logDir 'ollama_err.log'
    Start-Process -FilePath 'wsl.exe' -ArgumentList @('-d', $Distro, '--', 'bash', '-lc', 'exec ollama serve') `
        -WindowStyle Hidden -RedirectStandardOutput $ollamaOut -RedirectStandardError $ollamaErr
    Write-Host "  [1/3] Ollama  : starting in WSL ($Distro)..." -ForegroundColor Yellow
    $ok = $false
    for ($i = 0; $i -lt 45; $i++) {
        Start-Sleep -Seconds 1
        if (Test-Port 11434) { $ok = $true; break }
    }
    if ($ok) { Write-Host "  [1/3] Ollama  : UP (after $($i + 1)s)" -ForegroundColor Green }
    else      { Write-Host "  [1/3] Ollama  : still starting - cold boot after being idle can take a few minutes. It'll come up on its own; just wait and retry the Copilot chat. (log: $ollamaErr)" -ForegroundColor Yellow }
}

# Make sure the model the backend is configured for is actually pulled.
# Reads OLLAMA_MODEL from .env if present, else the backend's own default.
$model = 'gemma3:4b-it-q4_K_M'
$envFile = Join-Path $root '.env'
if (Test-Path $envFile) {
    $line = Select-String -Path $envFile -Pattern '^OLLAMA_MODEL=' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($line) { $model = ($line.Line -split '=', 2)[1].Trim() }
}
if (Test-Port 11434) {
    $have = wsl -d $Distro -- bash -lc "ollama list 2>/dev/null | awk '{print `$1}'"
    if ($have -notcontains $model) {
        Write-Host "  [1/3] Ollama  : model '$model' not pulled yet - pulling now (this can take a few minutes)..." -ForegroundColor Yellow
        wsl -d $Distro -- bash -lc "ollama pull $model"
    }
}

#--------------------------------------------------------------
# 2/3  DataPilot backend, inside WSL (.venv-wsl)
#--------------------------------------------------------------
if (Test-Port 8000) {
    Write-Host "  [2/3] Backend : already running (8000)" -ForegroundColor Green
} else {
    $venvCheck = wsl -d $Distro -- bash -lc "test -x '$wslRoot/.venv-wsl/bin/python' && echo OK"
    if ($venvCheck -ne 'OK') {
        Write-Host "  [2/3] Backend : .venv-wsl not found at $wslRoot/.venv-wsl - set it up first (see README)" -ForegroundColor Red
    } else {
        $backendOut = Join-Path $logDir 'backend_out.log'
        $backendErr = Join-Path $logDir 'backend_err.log'
        Start-Process -FilePath 'wsl.exe' -ArgumentList @('-d', $Distro, '--', 'bash', '-lc', "cd '$wslRoot' && exec ./.venv-wsl/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000") `
            -WindowStyle Hidden -RedirectStandardOutput $backendOut -RedirectStandardError $backendErr
        Write-Host "  [2/3] Backend : starting in WSL (logs: $backendOut)..." -ForegroundColor Yellow
        $ok = $false
        for ($i = 0; $i -lt $WaitSeconds; $i++) {
            Start-Sleep -Seconds 1
            try {
                $r = Invoke-WebRequest -Uri 'http://localhost:8000/health' -UseBasicParsing -TimeoutSec 2
                if ($r.StatusCode -eq 200) { $ok = $true; break }
            } catch { }
        }
        if ($ok) {
            Write-Host "  [2/3] Backend : UP (health 200 after $($i + 1)s)" -ForegroundColor Green
        } else {
            Write-Host "  [2/3] Backend : still starting - cold boot after being idle can take several minutes. Give it a bit, then refresh http://localhost:8000. (log: $backendErr)" -ForegroundColor Yellow
        }
    }
}

#--------------------------------------------------------------
# 3/3  Browser + demo checklist
#--------------------------------------------------------------
if ($NoBrowser) {
    Write-Host "  [3/3] Browser : skipped (-NoBrowser)" -ForegroundColor Gray
} else {
    Start-Process 'http://localhost:8000'
    Write-Host "  [3/3] Browser : opened http://localhost:8000" -ForegroundColor Green
}

Write-Host ""
Write-Host "  DEMO CHECKLIST" -ForegroundColor Cyan
Write-Host "    1. Press Ctrl+F5 once if anything looks stale"
Write-Host "    2. Data    -> load the Iris sample -> Overview/Quality/EDA fill in"
Write-Host "    3. Copilot -> send ONE warm-up question now; the first answer takes"
Write-Host "       ~60-90s (model loading), later answers are fast"
Write-Host "    4. Build Model (Simple mode) -> run the wizard end to end"
Write-Host ""
Write-Host "  STOP later:  .\start_project.ps1 -Stop" -ForegroundColor DarkGray
Write-Host ""
