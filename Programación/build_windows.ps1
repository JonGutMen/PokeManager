$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host " Construcción de PokéManager para Windows" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan

if (-not $IsWindows -and $env:OS -ne 'Windows_NT') {
    throw "Este script debe ejecutarse en Windows. PyInstaller no genera ejecutables Windows desde Linux/macOS."
}

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    throw "No se encuentra Python. Instala Python de 64 bits y vuelve a abrir PowerShell."
}

python -c "import sys, struct; print('Python:', sys.version); print('Arquitectura:', struct.calcsize('P') * 8, 'bits'); raise SystemExit(0 if struct.calcsize('P') * 8 == 64 else 2)"
if ($LASTEXITCODE -ne 0) { throw "Se necesita Python de 64 bits." }

Write-Host "[1/6] Instalando dependencias de compilación..." -ForegroundColor Yellow
python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "No se pudo actualizar pip." }
python -m pip install -r requirements-release.txt
if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar las dependencias." }

Write-Host "[2/6] Ejecutando pruebas automatizadas..." -ForegroundColor Yellow
python -m pytest -v
if ($LASTEXITCODE -ne 0) { throw "Las pruebas han fallado. No se generará el ejecutable." }

Write-Host "[3/6] Comprobando sintaxis..." -ForegroundColor Yellow
python -m compileall -q app_paths.py prepare_seed_database.py database controllers repositories services ui run_pokemanager.py
if ($LASTEXITCODE -ne 0) { throw "La compilación sintáctica ha fallado." }

Write-Host "[4/6] Preparando una copia de la base de datos inicial..." -ForegroundColor Yellow
if (-not (Test-Path .\data\pokemanager.db)) {
    Write-Warning "No se ha encontrado .\data\pokemanager.db. Se intentará localizar mediante POKEMANAGER_DATA_DIR."
}
python .\prepare_seed_database.py
if ($LASTEXITCODE -ne 0) { throw "No se pudo preparar la base de datos inicial. Revisa data/pokemanager.db y vuelve a intentarlo." }

Write-Host "[5/6] Eliminando compilaciones anteriores..."

$BuildDir = Join-Path $PSScriptRoot "build"
$DistDir = Join-Path $PSScriptRoot "dist"

if (Test-Path -LiteralPath $BuildDir) {
    Remove-Item -LiteralPath $BuildDir -Recurse -Force
}

if (Test-Path -LiteralPath $DistDir) {
    Remove-Item -LiteralPath $DistDir -Recurse -Force
}

Write-Host "[6/6] Construyendo PokeManager.exe..." -ForegroundColor Yellow
python -m PyInstaller --noconfirm --clean .\PokeManager.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller no pudo crear la distribución." }

$release = Join-Path $PSScriptRoot 'dist\PokeManager'
New-Item -ItemType Directory -Force -Path (Join-Path $release 'data') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $release 'config') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $release 'catalogos') | Out-Null
Copy-Item .\README_USUARIO.md (Join-Path $release 'README_USUARIO.md') -Force
$ConfigOrigen = Join-Path $PSScriptRoot "config"
$ConfigDestino = Join-Path $PSScriptRoot "dist\PokeManager\config"

if (Test-Path -LiteralPath $ConfigDestino) {
    Remove-Item -LiteralPath $ConfigDestino -Recurse -Force
}

if (Test-Path -LiteralPath $ConfigOrigen) {
    Copy-Item -LiteralPath $ConfigOrigen `
        -Destination (Split-Path -Parent $ConfigDestino) `
        -Recurse -Force
}
Copy-Item .\config\reglas_juego.json (Join-Path $release 'config\reglas_juego.json') -Force
Copy-Item .\catalogos\plantilla_*.csv (Join-Path $release 'catalogos') -Force

Write-Host ""
Write-Host "Construcción terminada." -ForegroundColor Green
Write-Host "Ejecutable: $release\PokeManager.exe" -ForegroundColor Green
Write-Host "Base inicial incluida en _internal\seed\pokemanager.db" -ForegroundColor Green
Write-Host "En el primer inicio se copiará a la carpeta de datos escribible si todavía no existe una base del usuario." -ForegroundColor Cyan
Write-Host "Distribuye la carpeta PokeManager completa, no solo el .exe." -ForegroundColor Cyan
