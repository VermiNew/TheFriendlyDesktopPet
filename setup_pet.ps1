# setup_pet.ps1
# Konfiguruje środowisko i uruchamia DesktopPet.
# Wymaga Pythona 3.10+ zainstalowanego w systemie.

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$PET_DIR = $PSScriptRoot

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

function Write-Step([string]$msg) {
    Write-Host "`n>> $msg" -ForegroundColor Cyan
}

function Write-OK([string]$msg) {
    Write-Host "   OK  $msg" -ForegroundColor Green
}

function Write-Fail([string]$msg) {
    Write-Host "   ERR $msg" -ForegroundColor Red
}

# ---------------------------------------------------------------------------
# 1. Python
# ---------------------------------------------------------------------------

Write-Step "Szukam Pythona..."

$python = $null
foreach ($cmd in @("python", "python3", "py")) {
    try {
        $ver = & $cmd --version 2>&1
        if ($ver -match "Python (\d+)\.(\d+)") {
            $major = [int]$Matches[1]
            $minor = [int]$Matches[2]
            if ($major -ge 3 -and $minor -ge 10) {
                $python = $cmd
                Write-OK "$ver  ($cmd)"
                break
            } else {
                Write-Fail "$ver jest za stary — wymagany Python 3.10+"
            }
        }
    } catch { }
}

if (-not $python) {
    Write-Fail "Nie znaleziono Pythona 3.10+."
    Write-Host "   Pobierz z: https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# ---------------------------------------------------------------------------
# 2. Pillow
# ---------------------------------------------------------------------------

Write-Step "Sprawdzam Pillow..."

$pillowOk = & $python -c "import PIL; print(PIL.__version__)" 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-OK "Pillow $pillowOk jest zainstalowany"
} else {
    Write-Host "   Instaluję Pillow..." -ForegroundColor Yellow
    & $python -m pip install --quiet Pillow
    if ($LASTEXITCODE -ne 0) {
        Write-Fail "Instalacja Pillow nie powiodła się."
        exit 1
    }
    Write-OK "Pillow zainstalowany"
}

# ---------------------------------------------------------------------------
# 3. Sprawdzam assety
# ---------------------------------------------------------------------------

Write-Step "Sprawdzam assety..."

$states = @("idle", "walk", "fall", "land", "climb", "sit", "click")
$missing = @()

foreach ($state in $states) {
    $folder = Join-Path $PET_DIR "assets\$state"
    $gif    = Join-Path $PET_DIR "assets\$state.gif"
    $pngs   = Get-ChildItem -Path $folder -Filter "*.png" -ErrorAction SilentlyContinue

    if ($pngs.Count -gt 0) {
        Write-OK "$state/  ($($pngs.Count) PNG)"
    } elseif (Test-Path $gif) {
        Write-Host "   OK  $state.gif  (fallback GIF)" -ForegroundColor DarkGray
    } else {
        Write-Host "   --  $state/  (brak — użyję placeholder)" -ForegroundColor DarkYellow
        $missing += $state
    }
}

if ($missing.Count -gt 0) {
    Write-Host "`n   Stany bez grafik: $($missing -join ', ')" -ForegroundColor DarkYellow
    Write-Host "   Wrzuć PNG do assets/<stan>/ i uruchom skrypt ponownie." -ForegroundColor DarkYellow
}

# ---------------------------------------------------------------------------
# 4. Uruchamianie
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "   Aby edytowac ustawienia: python configurator.py" -ForegroundColor DarkGray
Write-Step "Uruchamiam DesktopPet..."
Write-Host "   Prawy przycisk myszy na pecie -> Zamknij`n" -ForegroundColor DarkGray

Set-Location $PET_DIR
& $python main.py
