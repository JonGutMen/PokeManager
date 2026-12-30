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

Write-Host "[1/5] Instalando dependencias de compilación..." -ForegroundColor Yellow
python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "No se pudo actualizar pip." }
python -m pip install -r requirements-release.txt
if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar las dependencias." }

Write-Host "[2/5] Ejecutando pruebas automatizadas..." -ForegroundColor Yellow
python -m pytest -v
if ($LASTEXITCODE -ne 0) { throw "Las pruebas han fallado. No se generará el ejecutable." }

Write-Host "[3/5] Comprobando sintaxis..." -ForegroundColor Yellow
python -m compileall -q app_paths.py database controllers repositories services ui run_pokemanager.py
if ($LASTEXITCODE -ne 0) { throw "La compilación sintáctica ha fallado." }

Write-Host "[4/5] Eliminando compilaciones anteriores..." -ForegroundColor Yellow
if (Test-Path .\build) { Remove-Item .\build -Recurse -Force }
if (Test-Path .\dist\PokeManager) { Remove-Item .\dist\PokeManager -Recurse -Force }

Write-Host "[5/5] Construyendo PokeManager.exe..." -ForegroundColor Yellow
python -m PyInstaller --noconfirm --clean .\PokeManager.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller no pudo crear la distribución." }

$release = Join-Path $PSScriptRoot 'dist\PokeManager'
New-Item -ItemType Directory -Force -Path (Join-Path $release 'data') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $release 'config') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $release 'catalogos') | Out-Null
Copy-Item .\README_USUARIO.md (Join-Path $release 'README_USUARIO.md') -Force
Copy-Item .\config\reglas_juego.json (Join-Path $release 'config\reglas_juego.json') -Force
Copy-Item .\catalogos\plantilla_*.csv (Join-Path $release 'catalogos') -Force

Write-Host "" 
Write-Host "Construcción terminada." -ForegroundColor Green
Write-Host "Ejecutable: $release\PokeManager.exe" -ForegroundColor Green
Write-Host "Carpeta de datos: $release\data" -ForegroundColor Green
Write-Host "Distribuye la carpeta PokeManager completa, no solo el .exe." -ForegroundColor Cyan
