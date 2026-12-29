"""Consultas y operaciones de persistencia para especies y Pokémon configurados."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from database.models import (
    AprendizajeMovimiento, EspeciePokemon, Movimiento, MovimientoEquipado,
    Objeto, PokemonConfigurado,
)


class PokemonRepository:
    """Oculta las consultas SQLAlchemy relacionadas con Pokémon."""

    def listar_especies(self, session: Session, busqueda: str | None = None) -> list[EspeciePokemon]:
        statement = select(EspeciePokemon).order_by(EspeciePokemon.num_pokedex.asc())
        if busqueda:
            term = f"%{busqueda.strip()}%"
            statement = statement.where(
                EspeciePokemon.nombre.ilike(term)
                | (EspeciePokemon.num_pokedex.cast(str) == busqueda.strip())
            )
        return list(session.scalars(statement).all())

    def buscar_especie(self, session: Session, num_pokedex: int) -> EspeciePokemon | None:
        return session.get(EspeciePokemon, num_pokedex)

    def listar_por_equipo(self, session: Session, equipo_id: int) -> list[PokemonConfigurado]:
        statement = (
            select(PokemonConfigurado)
            .where(PokemonConfigurado.equipo_id == equipo_id)
            .options(joinedload(PokemonConfigurado.especie))
            .order_by(PokemonConfigurado.id.asc())
        )
        return list(session.scalars(statement).unique().all())

    def buscar_configurado(self, session: Session, equipo_id: int, pokemon_id: int) -> PokemonConfigurado | None:
        statement = (
            select(PokemonConfigurado)
            .where(
                PokemonConfigurado.id == pokemon_id,
                PokemonConfigurado.equipo_id == equipo_id,
            )
            .options(joinedload(PokemonConfigurado.especie))
        )
        return session.scalars(statement).unique().first()

    def crear_configuracion(
        self,
        session: Session,
        *,
        equipo_id: int,
        num_pokedex: int,
        nivel: int,
    ) -> PokemonConfigurado:
        pokemon = PokemonConfigurado(
            equipo_id=equipo_id,
            num_pokedex=num_pokedex,
            nivel=nivel,
        )
        session.add(pokemon)
        session.flush()
        return pokemon


    def buscar_configuracion_completa(self, session: Session, pokemon_id: int) -> PokemonConfigurado | None:
        statement = (
            select(PokemonConfigurado)
            .where(PokemonConfigurado.id == pokemon_id)
            .options(
                joinedload(PokemonConfigurado.especie),
                joinedload(PokemonConfigurado.objeto),
                selectinload(PokemonConfigurado.movimientos_equipados).joinedload(MovimientoEquipado.movimiento),
            )
        )
        return session.scalars(statement).unique().first()

    def listar_objetos(self, session: Session) -> list[Objeto]:
        return list(session.scalars(select(Objeto).order_by(Objeto.nombre.asc())).all())

    def buscar_objeto(self, session: Session, objeto_id: int) -> Objeto | None:
        return session.get(Objeto, objeto_id)

    def listar_movimientos_compatibles(self, session: Session, num_pokedex: int) -> list[Movimiento]:
        statement = (
            select(Movimiento)
            .join(AprendizajeMovimiento, AprendizajeMovimiento.movimiento_id == Movimiento.id)
            .where(AprendizajeMovimiento.num_pokedex == num_pokedex)
            .order_by(Movimiento.nombre.asc())
        )
        return list(session.scalars(statement).all())

    def listar_movimientos_compatibles_ids(self, session: Session, num_pokedex: int) -> set[int]:
        statement = select(AprendizajeMovimiento.movimiento_id).where(
            AprendizajeMovimiento.num_pokedex == num_pokedex
        )
        return set(session.scalars(statement).all())

    def reemplazar_movimientos(self, session: Session, pokemon: PokemonConfigurado, entries: list[dict]) -> None:
        # Se elimina primero en una operación de flush independiente para evitar
        # colisiones temporales con UNIQUE(pokemon_id, slot) al editar un slot.
        pokemon.movimientos_equipados.clear()
        session.flush()
        for entry in entries:
            session.add(
                MovimientoEquipado(
                    pokemon_id=pokemon.id,
                    slot=entry["slot"],
                    movimiento_id=entry["movimiento_id"],
                )
            )
        session.flush()

    def eliminar_configuracion(self, session: Session, pokemon: PokemonConfigurado) -> None:
        session.delete(pokemon)
