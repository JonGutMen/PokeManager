"""Repositorios de acceso a datos de PokéManager."""

from .catalogo_repository import CatalogoRepository
from .entrenador_repository import EntrenadorRepository
from .equipo_repository import EquipoRepository
from .pokemon_repository import PokemonRepository

__all__ = ["CatalogoRepository", "EntrenadorRepository", "EquipoRepository", "PokemonRepository"]
