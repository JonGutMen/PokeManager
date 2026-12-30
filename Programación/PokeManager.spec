# -*- mode: python ; coding: utf-8 -*-
"""Configuración PyInstaller de PokéManager (distribución onedir)."""

from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve()
SEED_DB = ROOT / "seed" / "pokemanager.db"
if not SEED_DB.is_file():
    raise FileNotFoundError(
        f"No existe {SEED_DB}. Ejecuta build_windows.ps1 para crear la plantilla "
        "desde data/pokemanager.db antes de construir la distribución."
    )

# Recursos de solo lectura incluidos en el paquete.
datas = [
    (str(ROOT / "config" / "reglas_juego.json"), "config"),
    (str(ROOT / "ui" / "assets" / "spin_up.png"), "ui/assets"),
    (str(ROOT / "ui" / "assets" / "spin_down.png"), "ui/assets"),
    (str(SEED_DB), "seed"),
]

# Plantillas de catálogo disponibles junto al ejecutable para facilitar su copia.
for template in sorted((ROOT / "catalogos").glob("plantilla_*.csv")):
    datas.append((str(template), "catalogos"))

hiddenimports = []
for package in ("database", "controllers", "repositories", "services", "ui"):
    hiddenimports += collect_submodules(package)
hiddenimports += collect_submodules("sqlalchemy.dialects.sqlite")

analysis = Analysis(
    [str(ROOT / "run_pokemanager.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "_pytest", "tests"],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="PokeManager",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version=str(ROOT / "version_info.txt"),
)

collection = COLLECT(
    exe,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="PokeManager",
)
