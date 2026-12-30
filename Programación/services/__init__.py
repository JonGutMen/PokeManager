"""Servicios de dominio de PokéManager.

Se exportan los servicios principales y se conserva el alias ``portapapeles``
por compatibilidad con pruebas o módulos de versiones anteriores de la Fase 7.
"""

from .calculadora_estadisticas import CalculadoraEstadisticas
from .contexto_sesion import ContextoSesion, ROLES_VALIDOS
from .reglas_juego import ReglasJuego, cargar_reglas
from .servicio_estadisticas import ServicioEstadisticas
from .servicio_permisos import ServicioPermisos
from .portapapeles_equipo import PortapapelesEquipo
from .servicio_registro_actividad import ServicioRegistroActividad
from .validador_configuracion import ValidadorConfiguracion

# Alias retrocompatible: permite el import antiguo
# `from services import portapapeles as PortapapelesEquipo`.
# El alias apunta a la clase, de modo que sigue siendo instanciable.
portapapeles = PortapapelesEquipo

__all__ = [
    "CalculadoraEstadisticas",
    "ContextoSesion",
    "ROLES_VALIDOS",
    "ReglasJuego",
    "cargar_reglas",
    "ServicioEstadisticas",
    "ServicioPermisos",
    "ServicioRegistroActividad",
    "ValidadorConfiguracion",
    "PortapapelesEquipo",
    "portapapeles",
]
