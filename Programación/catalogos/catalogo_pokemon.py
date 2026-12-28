from sqlalchemy.orm import Session
from database.models.especie_pokemon import EspeciePokemon
from database.repositories.pokemon_repository import PokemonRepository

class catalogoPokemon:
    def __init__(self, repositorio: PokemonRepository, session: Session):
        self._repositorio = repositorio
        self._session = session

    def listar(self) -> list[EspeciePokemon]:
        """devuelve todos los pokemon"""
        return self._repositorio.listar_especies(self._session)
    
    def buscar_por_numpokedex(self, id_pokemon:int) -> EspeciePokemon:
        """devuelve el pokemon correspondiente al nº pokedex"""
        especie = self._repositorio.buscar_por_numpokedex(self._session, id_pokemon)

        if especie is None:
            raise ValueError("El pokemon buscado no existe.")

        return especie


    def buscar_por_nombre(self, nombre_pokemon: str) -> list[EspeciePokemon]:
        """devuelve el pokemon que comienza por el nombre buscado."""
        nombre = nombre_pokemon.strip()

        if not nombre:
            return []

        return self._repositorio.listar_especies(self._session, busqueda=nombre)

    def filtrar(self, tipo: str | None = None, generacion:int | None = None) -> list[EspeciePokemon]:

        tipoPoke = tipo.strip() if tipo is not None else None

        if tipoPoke == "":
            tipoPoke = None

        return self._repositorio.filtrar(self._session, tipo=tipoPoke, generacion=generacion)

    def obtener_movimientos_compatibles(self, num_pokedex: int) -> list[Movimiento]:
        especie = self.buscar_por_numpokedex(num_pokedex)

        return self._repositorio.listar_movimientos_compatibles(self._session, especie_id=especie.id)

    def obtener_habilidades(self, num_pokedex: int) -> list[str]:
        especie = self.buscar_por_numpokedex(num_pokedex)

        return self._repositorio.obtener_habilidades(self._session, especie_id = especie.id)
        