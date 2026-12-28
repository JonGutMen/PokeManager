"""Utilidades comunes para controladores transaccionales."""

from collections.abc import Callable
from typing import TypeVar

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

T = TypeVar("T")


class BaseController:
    """Abre/cierra sesiones y aplica commit o rollback de forma consistente."""

    def __init__(self, session_factory: Callable[[], Session]):
        self.session_factory = session_factory

    def ejecutar(self, operation: Callable[[Session], T], *, commit: bool = False) -> T:
        session = self.session_factory()
        try:
            result = operation(session)
            if commit:
                session.commit()
            return result
        except IntegrityError as exc:
            session.rollback()
            raise ValueError(
                "No se pudo guardar la operación porque infringe una restricción de la base de datos. "
                "Comprueba los nombres duplicados y las relaciones entre registros."
            ) from exc
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
