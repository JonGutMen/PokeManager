"""Controladores de casos de uso de PokéManager."""

from .catalogo_controller import CatalogoController
from .entrenador_controller import EntrenadorController
from .equipo_controller import EquipoController
from .estadisticas_controller import EstadisticasController
from .pokemon_controller import PokemonController

__all__ = [
    "CatalogoController", "EntrenadorController", "EquipoController",
    "EstadisticasController", "PokemonController",
]
