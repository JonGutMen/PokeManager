import csv
from pathlib import Path


class CatalogoPokemon:
    """Permite añadir especies Pokémon a una plantilla CSV."""

    def __init__(self, ruta_csv: str | Path):
        self._ruta_csv = Path(ruta_csv)


    def anadir_especie(num_pokedex: int, nombre:str, especie:str, tipo1: str, tipo2:str | None, habilidad1: str | None, habilidad2: str | None, habilidad_oculta: str | None, generacion: int, hp:int, ataque:int, defensa:int, ataque_especial: int, defensa_especial: int, velocidad: int):
        if(num_pokedex <= 0):
            raise ValueError("el numero de la pokedex tiene que ser un entero positivo")

        if(nombre is None | especie is None | tipo1 is None):
            raise ValueError("Nombre, especie y tipo1 no pueden estar vacíos")

        if(generacion <= 0 | generacion > 9):
            raise ValueError("La generación no es válida")

        if(hp <= 0 | ataque <= 0 | defensa <= 0 | defensa_especial <= 0 | ataque_especial <= 0 | velocidad <= 0):
            raise ValueError("Ninguna de las estadísticas debe ser negativa")

        with self._ruta_csv.open(
            mode="r", encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)

            for fila in lector:
                print(fila)

        

    def existe(self, num_pokedex: int ) -> bool:
        with self._ruta_csv.open(
                    mode="r", encoding="utf-8-sig", newline="") as archivo:
                    lector = csv.DictReader(archivo)
        
                    for fila in lector:
                        numleido = int(fila["num_pokedex"])
                        if numleido == num_pokedex:
                            return True

                    return False



    def validar_especie(self, datos: dict) -> None:

        for campo in ("nombre", "especie", "tipo1"):
            valor = datos.get(campo)
            
            if not isinstance(valor, str):
                raise ValueError(f"el campo {campo} no es texto plano")

            valor = valor.strip()

            if not valor:
                raise ValueError(f"El campo {campo} no puede estar vacío")

        for campo in ("generacion", "num_pokedex"):
            valor = datos.get(campo)

            if not isinstance(valor, int):
                raise ValueError(f"El campo {campo} debe ser texto.")