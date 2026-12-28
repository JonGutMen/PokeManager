"""Consultas y operaciones de persistencia para especies y Pokémon configurados."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from database.models import EspeciePokemon, PokemonConfigurado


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

    def buscar_especie(self, session: Session, especie_id: int) -> EspeciePokemon | None:
        return session.get(EspeciePokemon, especie_id)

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
        especie_id: int,
        nivel: int,
    ) -> PokemonConfigurado:
        pokemon = PokemonConfigurado(
            equipo_id=equipo_id,
            especie_id=especie_id,
            nivel=nivel,
        )
        session.add(pokemon)
        session.flush()
        return pokemon

    def eliminar_configuracion(self, session: Session, pokemon: PokemonConfigurado) -> None:
        session.delete(pokemon)
