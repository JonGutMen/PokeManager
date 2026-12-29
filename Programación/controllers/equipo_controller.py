"""Casos de uso de creación/borrado de equipos y gestión de su roster."""

from sqlalchemy.orm import Session

from controllers.base_controller import BaseController
from repositories.entrenador_repository import EntrenadorRepository
from repositories.equipo_repository import EquipoRepository


class EquipoController(BaseController):
    def __init__(
        self,
        session_factory,
        equipo_repository: EquipoRepository | None = None,
        entrenador_repository: EntrenadorRepository | None = None,
        *,
        session_context=None,
        activity_service=None,
    ):
        super().__init__(session_factory, session_context=session_context, activity_service=activity_service)
        self.repository = equipo_repository or EquipoRepository()
        self.entrenador_repository = entrenador_repository or EntrenadorRepository()

    def listar_equipos(self) -> list[dict]:
        def operation(session: Session) -> list[dict]:
            teams = self.repository.listar(session)
            return [
                {
                    "id": team.id,
                    "nombre": team.nombre,
                    "entrenador_id": team.entrenador_id,
                    "entrenador": team.entrenador.nombre,
                    "numero_pokemon": len(team.pokemon),
                }
                for team in teams
            ]

        return self.ejecutar(operation)

    def crear_equipo(self, nombre: str, entrenador_id: int) -> dict:
        normalized = (nombre or "").strip()
        if not normalized:
            raise ValueError("El nombre del equipo es obligatorio.")
        if not isinstance(entrenador_id, int) or entrenador_id <= 0:
            raise ValueError("Selecciona un entrenador válido.")

        def operation(session: Session) -> dict:
            trainer = self.entrenador_repository.buscar_por_id(session, entrenador_id)
            if trainer is None:
                raise ValueError("El entrenador seleccionado no existe.")
            team = self.repository.crear(session, normalized, entrenador_id)
            return {
                "id": team.id,
                "nombre": team.nombre,
                "entrenador_id": entrenador_id,
                "entrenador": trainer.nombre,
                "numero_pokemon": 0,
            }

        result = self.ejecutar(operation, commit=True)
        self.registrar_actividad("EquipoCreado", "Equipo", result["id"], {
            "nombre": result["nombre"], "entrenador": result["entrenador"],
            "entrenador_id": result["entrenador_id"],
        })
        return result

    def eliminar_equipo(self, equipo_id: int) -> str:
        def operation(session: Session) -> str:
            team = self.repository.buscar_por_id(session, equipo_id)
            if team is None:
                raise ValueError("El equipo seleccionado ya no existe.")
            name = team.nombre
            self.repository.eliminar(session, team)
            return name

        name = self.ejecutar(operation, commit=True)
        self.registrar_actividad("EquipoEliminado", "Equipo", equipo_id, {"nombre": name})
        return name
