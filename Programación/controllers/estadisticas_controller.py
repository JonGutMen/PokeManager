"""Generación de informes semanales de actividad, reservada al administrador."""

from datetime import datetime

from controllers.base_controller import BaseController
from services.servicio_estadisticas import ServicioEstadisticas
from services.servicio_permisos import ServicioPermisos


class EstadisticasController(BaseController):
    def __init__(self, session_factory, stats_service: ServicioEstadisticas,
                 *, session_context=None, activity_service=None):
        super().__init__(session_factory, session_context=session_context, activity_service=activity_service)
        self.stats_service = stats_service
        self.permisos = ServicioPermisos(self.session_context)

    def generar_informe_semanal(self, fecha_referencia: datetime | None = None) -> dict:
        self.permisos.exigir_administrador("Generar informes semanales")
        report = self.stats_service.generar_informe_semanal(fecha_referencia)
        self.registrar_actividad(
            "InformeSemanalGenerado", "Informe", None,
            {"inicio": report["inicio"], "fin": report["fin"], "total_eventos": report["total_eventos"]},
        )
        return report
