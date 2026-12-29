"""Importa todos los modelos para registrar sus tablas en Base.metadata."""

from .entrenador import Entrenador
from .equipo import Equipo
from .especie_pokemon import EspeciePokemon
from .pokemon_configurado import PokemonConfigurado
from .objeto import Objeto
from .movimiento import Movimiento
from .movimiento_equipado import MovimientoEquipado
from .aprendizaje_movimiento import AprendizajeMovimiento

__all__ = [
    "Entrenador",
    "Equipo",
    "EspeciePokemon",
    "PokemonConfigurado",
    "Objeto",
    "Movimiento",
    "MovimientoEquipado",
    "AprendizajeMovimiento",
]
