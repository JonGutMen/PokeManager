"""Repositorios de acceso a datos de PokéManager."""

from .entrenador_repository import EntrenadorRepository
from .equipo_repository import EquipoRepository
from .pokemon_repository import PokemonRepository

__all__ = ["EntrenadorRepository", "EquipoRepository", "PokemonRepository"]
