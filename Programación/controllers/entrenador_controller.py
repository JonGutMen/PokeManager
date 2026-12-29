"""Casos de uso de alta, consulta y baja de entrenadores."""

from sqlalchemy.orm import Session

from controllers.base_controller import BaseController
from repositories.entrenador_repository import EntrenadorRepository


class EntrenadorController(BaseController):
    def __init__(self, session_factory, repository: EntrenadorRepository | None = None, *,
                 session_context=None, activity_service=None):
        super().__init__(session_factory, session_context=session_context, activity_service=activity_service)
        self.repository = repository or EntrenadorRepository()

    def listar_entrenadores(self) -> list[dict]:
        def operation(session: Session) -> list[dict]:
            trainers = self.repository.listar(session)
            return [
                {
                    "id": trainer.id,
                    "nombre": trainer.nombre,
                    "numero_equipos": len(trainer.equipos),
                }
                for trainer in trainers
            ]

        return self.ejecutar(operation)

    def crear_entrenador(self, nombre: str) -> dict:
        normalized = (nombre or "").strip()
        if not normalized:
            raise ValueError("El nombre del entrenador es obligatorio.")

        def operation(session: Session) -> dict:
            if self.repository.buscar_por_nombre(session, normalized):
                raise ValueError(f"Ya existe un entrenador llamado '{normalized}'.")
            trainer = self.repository.crear(session, normalized)
            return {"id": trainer.id, "nombre": trainer.nombre, "numero_equipos": 0}

        result = self.ejecutar(operation, commit=True)
        self.registrar_actividad("EntrenadorCreado", "Entrenador", result["id"], {"nombre": result["nombre"]})
        return result

    def eliminar_entrenador(self, entrenador_id: int) -> str:
        def operation(session: Session) -> str:
            trainer = self.repository.buscar_por_id(session, entrenador_id)
            if trainer is None:
                raise ValueError("El entrenador seleccionado ya no existe.")
            name = trainer.nombre
            # El modelo configura borrado en cascada de sus equipos y Pokémon asociados.
            self.repository.eliminar(session, trainer)
            return name

        name = self.ejecutar(operation, commit=True)
        self.registrar_actividad("EntrenadorEliminado", "Entrenador", entrenador_id, {"nombre": name})
        return name
