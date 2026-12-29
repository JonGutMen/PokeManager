"""Contexto de rol de la sesión local (no representa autenticación)."""

from dataclasses import dataclass


ROLES_VALIDOS = ("Usuario", "Administrador")


@dataclass
class ContextoSesion:
    """Guarda el rol activo durante la ejecución de la aplicación."""

    rol: str = "Usuario"

    def __post_init__(self) -> None:
        self.cambiar_rol(self.rol)

    def cambiar_rol(self, rol: str) -> None:
        valor = str(rol).strip()
        if valor not in ROLES_VALIDOS:
            raise ValueError(f"Rol no válido. Valores admitidos: {', '.join(ROLES_VALIDOS)}.")
        self.rol = valor

    @property
    def es_administrador(self) -> bool:
        return self.rol == "Administrador"
