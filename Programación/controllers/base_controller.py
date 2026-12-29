"""Utilidades comunes para controladores transaccionales y actividad local."""

from collections.abc import Callable
from typing import Any, TypeVar
import warnings

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from services.contexto_sesion import ContextoSesion

T = TypeVar("T")


class BaseController:
    """Abre/cierra sesiones y aplica commit/rollback de forma consistente."""

    def __init__(
        self,
        session_factory: Callable[[], Session],
        *,
        session_context: ContextoSesion | None = None,
        activity_service=None,
    ):
        self.session_factory = session_factory
        self.session_context = session_context or ContextoSesion()
        self.activity_service = activity_service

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

    def registrar_actividad(
        self,
        accion: str,
        tipo_entidad: str,
        entidad_id: int | str | None = None,
        detalles: dict[str, Any] | None = None,
    ) -> None:
        """Registra después del commit; un fallo del fichero no revierte datos ya confirmados."""
        if self.activity_service is None:
            return
        try:
            self.activity_service.registrar_evento(
                rol=self.session_context.rol,
                accion=accion,
                tipo_entidad=tipo_entidad,
                entidad_id=entidad_id,
                detalles=detalles or {},
            )
        except OSError as exc:
            warnings.warn(f"No se pudo registrar la actividad local: {exc}", RuntimeWarning)
