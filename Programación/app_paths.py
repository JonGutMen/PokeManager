"""Resolución centralizada de recursos y datos para desarrollo y distribución.

En modo desarrollo, los datos quedan en ./data. En una distribución PyInstaller,
se guardan junto al ejecutable (carpeta data), de modo que la aplicación sea
portable cuando se descomprime en una ubicación con permisos de escritura.
Si la carpeta no es escribible, se utiliza %LOCALAPPDATA%/PokeManager/data.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_FOLDER_NAME = "PokeManager"


def is_frozen() -> bool:
    """Indica si el proceso se está ejecutando desde un paquete PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def application_dir() -> Path:
    """Carpeta raíz del proyecto o carpeta que contiene el ejecutable."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def resource_path(relative_path: str | Path) -> Path:
    """Resuelve un recurso incluido en el proyecto o en el bundle PyInstaller."""
    relative = Path(relative_path)
    if relative.is_absolute():
        return relative

    bundle_root = Path(getattr(sys, "_MEIPASS", application_dir()))
    bundled = bundle_root / relative
    if bundled.exists():
        return bundled

    return application_dir() / relative


def get_data_dir() -> Path:
    """Devuelve y crea la carpeta persistente de datos de la aplicación.

    POKEMANAGER_DATA_DIR permite establecer una ubicación personalizada.
    En Windows empaquetado se prefiere ./data junto al ejecutable; si no se
    puede escribir allí, se recurre a la carpeta local del usuario.
    """
    override = os.environ.get("POKEMANAGER_DATA_DIR")
    if override:
        target = Path(override).expanduser().resolve()
        target.mkdir(parents=True, exist_ok=True)
        return target

    preferred = application_dir() / "data"
    try:
        preferred.mkdir(parents=True, exist_ok=True)
        # Comprobar permiso real de escritura sin dejar archivos residuales.
        probe = preferred / ".write_test"
        probe.touch(exist_ok=True)
        probe.unlink(missing_ok=True)
        return preferred
    except OSError:
        if os.name == "nt":
            base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        else:
            base = Path.home() / ".local" / "share"
        fallback = base / APP_FOLDER_NAME / "data"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback
