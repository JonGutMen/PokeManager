"""Consultas y operaciones de persistencia para entrenadores."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from database.models import Entrenador


class EntrenadorRepository:
    """Oculta las consultas SQLAlchemy relacionadas con Entrenador."""

    def listar(self, session: Session) -> list[Entrenador]:
        statement = (
            select(Entrenador)
            .options(selectinload(Entrenador.equipos))
            .order_by(Entrenador.nombre.asc())
        )
        return list(session.scalars(statement).all())

    def buscar_por_id(self, session: Session, entrenador_id: int) -> Entrenador | None:
        statement = (
            select(Entrenador)
            .where(Entrenador.id == entrenador_id)
            .options(selectinload(Entrenador.equipos))
        )
        return session.scalar(statement)

    def buscar_por_nombre(self, session: Session, nombre: str) -> Entrenador | None:
        statement = select(Entrenador).where(Entrenador.nombre == nombre)
        return session.scalar(statement)

    def guardar(self, session: Session, entrenador: Entrenador) -> Entrenador:
        session.add(entrenador)
        session.flush()
        return entrenador

    def crear(self, session: Session, nombre: str) -> Entrenador:
        return self.guardar(session, Entrenador(nombre=nombre))

    def eliminar(self, session: Session, entrenador: Entrenador) -> None:
        session.delete(entrenador)
