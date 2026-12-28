from database.models.especie_pokemon import EspeciePokemon
from database.repositories.pokemon_repository import PokemonRepository

class catalogoPokemon:
    def __init__(self, repositorio: PokemonRepository):
        self._repositorio = repositorio

    def listar(self) -> list[EspeciePokemon]:
        """devuelve todos los pokemon"""
        return self._repositorio.listar()
    
    def buscar_por_numpokedex(self, id_pokemon:int) -> EspeciePokemon:
        """devuelve el pokemon correspondiente al nº pokedex"""
        especie = self._repositorio.buscar_por_id(id_pokemon)

        if especie is None:
            raise ValueError("El pokemon buscado no existe.")

        return especie


    def buscar_por_nombre(self, nombre_pokemon: str) -> list[EspeciePokemon]:
        """devuelve el pokemon que comienza por el nombre buscado."""
        nombre = nombre_pokemon.strip()

        if not nombre:
            return []

        return self._repositorio.buscar_por_nombre(nombre)

    def filtrar(self, tipo: str | None = None, generacion:int | None = None) -> list[EspeciePokemon]:

        tipoPoke = tipo.strip() if tipo is not None else None

        if tipoPoke == "":
            tipoPoke = None

        return self._repositorio.filtrar(tipo=tipoPoke, generacion=generacion)

    def obtener_movimientos_compatibles(self, num_pokedex: int) -> list[Movimiento]:
        self.buscar_por_numpokedex(num_pokedex)

        return self._repositorio.obtener_movimientos_compatibles(num_pokedex)
        