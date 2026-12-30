"""Crea seed/pokemanager.db desde la base de datos actual del proyecto.

Usa SQLite backup API en vez de copiar bytes directamente, para generar una
instantánea consistente y validar su integridad antes de empaquetarla.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from database.connection import DB_PATH

ROOT = Path(__file__).resolve().parent


def create_seed_database(source: Path, destination: Path) -> Path:
    source = source.expanduser().resolve()
    destination = destination.expanduser().resolve()

    if not source.is_file():
        raise FileNotFoundError(
            f"No existe la base de datos de origen: {source}. "
            "Coloca tu pokemanager.db en data/ o configura POKEMANAGER_DATA_DIR."
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.unlink(missing_ok=True)

    source_connection = None
    destination_connection = None
    try:
        source_connection = sqlite3.connect(str(source))
        destination_connection = sqlite3.connect(str(temporary))
        source_connection.backup(destination_connection)
        destination_connection.commit()
        integrity = destination_connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise RuntimeError(f"La copia no supera integrity_check: {integrity!r}")
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    finally:
        if destination_connection is not None:
            destination_connection.close()
        if source_connection is not None:
            source_connection.close()

    temporary.replace(destination)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description="Preparar la base de datos inicial de PokéManager.")
    parser.add_argument("--source", type=Path, default=DB_PATH, help="Base SQLite actual.")
    parser.add_argument(
        "--destination",
        type=Path,
        default=ROOT / "seed" / "pokemanager.db",
        help="Ruta de la plantilla que PyInstaller incluirá en el paquete.",
    )
    args = parser.parse_args()

    result = create_seed_database(args.source, args.destination)
    print(f"Base inicial preparada: {result}")
    print(f"Tamaño: {result.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
