"""Configuración de SQLite y sesiones de SQLAlchemy.

En una distribución nueva, instala una copia de seed/pokemanager.db en la
carpeta de datos escribible del usuario. Nunca sobrescribe una base ya creada.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app_paths import get_data_dir, resource_path
from database.base import Base


def install_seed_database(
    data_dir: Path | None = None,
    seed_path: Path | None = None,
) -> Path:
    """Instala la base inicial si todavía no existe una base de usuario.

    La copia se realiza mediante sqlite3.Connection.backup(), que genera una
    instantánea SQLite consistente (incluidos cambios confirmados en WAL).
    La base existente nunca se reemplaza.
    """
    target_dir = Path(data_dir) if data_dir is not None else get_data_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "pokemanager.db"

    if target.exists():
        return target

    seed = Path(seed_path) if seed_path is not None else resource_path("seed/pokemanager.db")
    if not seed.is_file():
        # En desarrollo puede no existir una plantilla: init_db creará una
        # base vacía. El proceso de distribución, en cambio, exige la plantilla.
        return target

    temporary = target.with_name(target.name + ".initializing")
    temporary.unlink(missing_ok=True)
    source_connection = None
    destination_connection = None
    try:
        source_connection = sqlite3.connect(str(seed.resolve()))
        destination_connection = sqlite3.connect(str(temporary.resolve()))
        source_connection.backup(destination_connection)
        destination_connection.commit()
        integrity = destination_connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise RuntimeError(f"La base de datos inicial no supera integrity_check: {integrity!r}")
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    finally:
        if destination_connection is not None:
            destination_connection.close()
        if source_connection is not None:
            source_connection.close()

    # Publicación atómica: nunca deja un archivo parcial como base de usuario.
    temporary.replace(target)
    return target


DATA_DIR = get_data_dir()
DB_PATH = install_seed_database(DATA_DIR)


def create_db_engine(database_url: str | None = None, *, echo: bool = False) -> Engine:
    """Crea un motor SQLAlchemy.

    Por defecto utiliza data/pokemanager.db en la carpeta de datos de la
    aplicación. Acepta una URL distinta (por ejemplo sqlite:///:memory:)
    para pruebas automatizadas.
    """
    if database_url is None:
        data_dir = get_data_dir()
        database_url = f"sqlite:///{(data_dir / 'pokemanager.db').as_posix()}"

    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    db_engine = create_engine(
        database_url,
        echo=echo,
        future=True,
        connect_args=connect_args,
    )

    if database_url.startswith("sqlite"):
        @event.listens_for(db_engine, "connect")
        def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
            """SQLite no aplica claves foráneas si no se activa este PRAGMA."""
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return db_engine


engine = create_db_engine()
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
    class_=Session,
)


def init_db() -> None:
    """Crea las tablas que todavía no existan sin eliminar datos."""
    import database.models  # noqa: F401

    get_data_dir().mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    """Proporciona una sesión con commit/rollback y cierre automáticos."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
