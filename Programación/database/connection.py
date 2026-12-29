"""Configuración de SQLite y sesiones de SQLAlchemy."""

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from database.base import Base


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "pokemanager.db"


def create_db_engine(database_url: str | None = None, *, echo: bool = False) -> Engine:
    """Crea un motor SQLAlchemy.

    Por defecto utiliza data/pokemanager.db dentro del proyecto. Acepta una URL
    distinta (por ejemplo sqlite:///:memory:) para pruebas automatizadas.
    """
    if database_url is None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        database_url = f"sqlite:///{DB_PATH.as_posix()}"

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
    """Crea las tablas que todavía no existan.

    create_all no actualiza tablas preexistentes. Para cambios futuros de esquema
    será necesario introducir migraciones (por ejemplo, Alembic).
    """
    # Importar los modelos registra sus tablas en Base.metadata.
    import database.models  # noqa: F401

    DATA_DIR.mkdir(parents=True, exist_ok=True)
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
