"""Casos de uso para añadir/retirar Pokémon configurados de los equipos."""

from sqlalchemy.orm import Session

from controllers.base_controller import BaseController
from repositories.equipo_repository import EquipoRepository
from repositories.pokemon_repository import PokemonRepository


class PokemonController(BaseController):
    MAX_POKEMON_POR_EQUIPO = 6

    def __init__(
        self,
        session_factory,
        pokemon_repository: PokemonRepository | None = None,
        equipo_repository: EquipoRepository | None = None,
    ):
        super().__init__(session_factory)
        self.repository = pokemon_repository or PokemonRepository()
        self.equipo_repository = equipo_repository or EquipoRepository()

    def listar_especies(self, busqueda: str | None = None) -> list[dict]:
        def operation(session: Session) -> list[dict]:
            species = self.repository.listar_especies(session, busqueda)
            return [
                {
                    "id": item.id,
                    "num_pokedex": item.num_pokedex,
                    "nombre": item.nombre,
                    "tipo1": item.tipo1,
                    "tipo2": item.tipo2,
                    "generacion": item.generacion,
                    "hp": item.hp,
                    "ataque": item.ataque,
                    "defensa": item.defensa,
                    "ataque_especial": item.ataque_especial,
                    "defensa_especial": item.defensa_especial,
                    "velocidad": item.velocidad,
                }
                for item in species
            ]

        return self.ejecutar(operation)

    def listar_pokemon_equipo(self, equipo_id: int) -> list[dict]:
        def operation(session: Session) -> list[dict]:
            team = self.equipo_repository.buscar_por_id(session, equipo_id)
            if team is None:
                raise ValueError("El equipo seleccionado no existe.")
            pokemon_list = self.repository.listar_por_equipo(session, equipo_id)
            return [
                {
                    "id": pokemon.id,
                    "especie_id": pokemon.especie_id,
                    "num_pokedex": pokemon.especie.num_pokedex,
                    "nombre": pokemon.especie.nombre,
                    "nivel": pokemon.nivel,
                }
                for pokemon in pokemon_list
            ]

        return self.ejecutar(operation)

    def anadir_pokemon(self, equipo_id: int, especie_id: int, nivel: int = 1) -> dict:
        if not isinstance(nivel, int) or nivel < 1:
            raise ValueError("El nivel debe ser un número entero mayor o igual que 1.")

        def operation(session: Session) -> dict:
            team = self.equipo_repository.buscar_por_id(session, equipo_id)
            if team is None:
                raise ValueError("El equipo seleccionado no existe.")

            species = self.repository.buscar_especie(session, especie_id)
            if species is None:
                raise ValueError("La especie seleccionada no existe en la Pokédex.")

            current_count = self.equipo_repository.contar_pokemon(session, equipo_id)
            if current_count >= self.MAX_POKEMON_POR_EQUIPO:
                raise ValueError("El equipo ya contiene seis Pokémon. No se pueden añadir más.")

            pokemon = self.repository.crear_configuracion(
                session,
                equipo_id=equipo_id,
                especie_id=especie_id,
                nivel=nivel,
            )
            return {
                "id": pokemon.id,
                "especie_id": pokemon.especie_id,
                "num_pokedex": species.num_pokedex,
                "nombre": species.nombre,
                "nivel": pokemon.nivel,
            }

        return self.ejecutar(operation, commit=True)

    def quitar_pokemon(self, equipo_id: int, pokemon_id: int) -> str:
        def operation(session: Session) -> str:
            pokemon = self.repository.buscar_configurado(session, equipo_id, pokemon_id)
            if pokemon is None:
                raise ValueError("El Pokémon seleccionado no pertenece a ese equipo o ya no existe.")
            name = pokemon.especie.nombre
            self.repository.eliminar_configuracion(session, pokemon)
            return name

        return self.ejecutar(operation, commit=True)
