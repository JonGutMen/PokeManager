"""Casos de uso de creación/borrado de equipos y gestión de su roster."""

from sqlalchemy.orm import Session

from controllers.base_controller import BaseController
from repositories.entrenador_repository import EntrenadorRepository
from repositories.equipo_repository import EquipoRepository
from services.portapapeles_equipo import PortapapelesEquipo


class EquipoController(BaseController):
    def __init__(
        self,
        session_factory,
        equipo_repository: EquipoRepository | None = None,
        entrenador_repository: EntrenadorRepository | None = None,
        *,
        session_context=None,
        activity_service=None,
        portapapeles_service: PortapapelesEquipo | None = None,
    ):
        super().__init__(session_factory, session_context=session_context, activity_service=activity_service)
        self.repository = equipo_repository or EquipoRepository()
        self.entrenador_repository = entrenador_repository or EntrenadorRepository()
        self.portapapeles = portapapeles_service or PortapapelesEquipo()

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


    def copiar_equipo(self, equipo_id: int) -> dict:
        """Copia en memoria la estructura y configuración completa de un equipo."""
        if isinstance(equipo_id, bool) or not isinstance(equipo_id, int) or equipo_id <= 0:
            raise ValueError("Selecciona un equipo válido para copiar.")

        snapshot = self.ejecutar(lambda session: self.repository.crear_snapshot(session, equipo_id))
        self.portapapeles.guardar(snapshot)
        summary = self.portapapeles.resumen()
        self.registrar_actividad("EquipoCopiado", "Equipo", equipo_id, {
            "nombre": summary["nombre"],
            "numero_pokemon": summary["numero_pokemon"],
        })
        return summary

    def pegar_equipo(self, nombre: str, entrenador_id: int) -> dict:
        """Pega la última copia como equipo nuevo, asignando IDs nuevos a los ejemplares."""
        normalized = (nombre or "").strip()
        if not normalized:
            raise ValueError("El nombre del nuevo equipo es obligatorio.")
        if isinstance(entrenador_id, bool) or not isinstance(entrenador_id, int) or entrenador_id <= 0:
            raise ValueError("Selecciona un entrenador válido para pegar el equipo.")

        snapshot = self.portapapeles.obtener()
        if snapshot is None:
            raise ValueError("No hay ningún equipo copiado. Copia primero un equipo.")

        def operation(session: Session) -> dict:
            trainer = self.entrenador_repository.buscar_por_id(session, entrenador_id)
            if trainer is None:
                raise ValueError("El entrenador de destino no existe.")
            team = self.repository.crear_desde_snapshot(
                session, snapshot, normalized, entrenador_id
            )
            return {
                "id": team.id,
                "nombre": team.nombre,
                "entrenador_id": trainer.id,
                "entrenador": trainer.nombre,
                "numero_pokemon": len(snapshot.get("pokemon", [])),
            }

        result = self.ejecutar(operation, commit=True)
        self.registrar_actividad("EquipoPegado", "Equipo", result["id"], {
            "nombre": result["nombre"],
            "equipo_origen_id": snapshot.get("equipo_id"),
            "entrenador_id": result["entrenador_id"],
            "numero_pokemon": result["numero_pokemon"],
        })
        return result

    def duplicar_equipo(self, equipo_id: int, nombre: str | None = None) -> dict:
        """Crea una copia del equipo dentro del mismo entrenador."""
        summary = self.copiar_equipo(equipo_id)
        new_name = (nombre or f"{summary['nombre']} (copia)").strip()
        result = self.pegar_equipo(new_name, summary["entrenador_id"])
        self.registrar_actividad("EquipoDuplicado", "Equipo", result["id"], {
            "equipo_origen_id": equipo_id,
            "nombre_origen": summary["nombre"],
            "nombre_copia": result["nombre"],
            "entrenador_id": result["entrenador_id"],
        })
        return result
