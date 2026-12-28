"""Consultas y operaciones de persistencia para equipos."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from database.models import Equipo, PokemonConfigurado


class EquipoRepository:
    """Oculta las consultas SQLAlchemy relacionadas con Equipo."""

    def listar(self, session: Session) -> list[Equipo]:
        statement = (
            select(Equipo)
            .options(joinedload(Equipo.entrenador), selectinload(Equipo.pokemon))
            .order_by(Equipo.nombre.asc(), Equipo.id.asc())
        )
        return list(session.scalars(statement).unique().all())

    def buscar_por_id(self, session: Session, equipo_id: int) -> Equipo | None:
        statement = (
            select(Equipo)
            .where(Equipo.id == equipo_id)
            .options(joinedload(Equipo.entrenador), selectinload(Equipo.pokemon))
        )
        return session.scalars(statement).unique().first()

    def contar_pokemon(self, session: Session, equipo_id: int) -> int:
        statement = select(func.count()).select_from(PokemonConfigurado).where(
            PokemonConfigurado.equipo_id == equipo_id
        )
        return int(session.scalar(statement) or 0)

    def crear(self, session: Session, nombre: str, entrenador_id: int) -> Equipo:
        equipo = Equipo(nombre=nombre, entrenador_id=entrenador_id)
        session.add(equipo)
        session.flush()
        return equipo

    def eliminar(self, session: Session, equipo: Equipo) -> None:
        session.delete(equipo)
