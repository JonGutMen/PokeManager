"""Comprobaciones centralizadas de permisos por rol."""

from services.contexto_sesion import ContextoSesion


class ServicioPermisos:
    def __init__(self, contexto: ContextoSesion):
        self.contexto = contexto

    def es_administrador(self) -> bool:
        return self.contexto.es_administrador

    def exigir_administrador(self, operacion: str = "Esta operación") -> None:
        if not self.es_administrador():
            raise PermissionError(
                f"{operacion} está reservada al rol Administrador. "
                "Cambia el rol de la sesión local para continuar."
            )
