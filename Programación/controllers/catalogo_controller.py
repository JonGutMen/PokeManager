"""Casos de uso administrativos para mantener objetos y movimientos."""

from sqlalchemy.orm import Session

from controllers.base_controller import BaseController
from repositories.catalogo_repository import CatalogoRepository
from services.servicio_permisos import ServicioPermisos
from database.import_catalog import import_species


class CatalogoController(BaseController):
    def __init__(self, session_factory, repository=None, *, session_context=None, activity_service=None):
        super().__init__(session_factory, session_context=session_context, activity_service=activity_service)
        self.repository = repository or CatalogoRepository()
        self.permisos = ServicioPermisos(self.session_context)

    @staticmethod
    def _texto(value, label: str, *, required: bool = False, max_length: int | None = None):
        if value is None:
            text = ""
        else:
            text = str(value).strip()
        if required and not text:
            raise ValueError(f"El campo {label} es obligatorio.")
        if max_length is not None and len(text) > max_length:
            raise ValueError(f"El campo {label} no puede superar {max_length} caracteres.")
        return text or None

    @staticmethod
    def _optional_int(value, label: str, minimum: int = 0, maximum: int | None = None):
        if value in (None, ""):
            return None
        if isinstance(value, bool):
            raise ValueError(f"{label} debe ser un número entero.")
        try:
            number = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{label} debe ser un número entero.") from None
        if str(value).strip() not in (str(number), f"{number}.0") and not isinstance(value, int):
            raise ValueError(f"{label} debe ser un número entero.")
        if number < minimum or (maximum is not None and number > maximum):
            suffix = f" y {maximum}" if maximum is not None else ""
            raise ValueError(f"{label} debe estar entre {minimum}{suffix}.")
        return number

    def importar_especies(self, path: str) -> dict:
        """Importa o actualiza el catálogo de especies desde CSV/JSON (solo Administrador)."""
        self.permisos.exigir_administrador("Importar el catálogo de especies")
        if not str(path or "").strip():
            raise ValueError("Selecciona un fichero CSV o JSON.")

        created, updated = self.ejecutar(
            lambda session: import_species(session, path),
            commit=True,
        )
        result = {"creadas": created, "actualizadas": updated, "total": created + updated}
        self.registrar_actividad("CatalogoEspeciesImportado", "CatalogoEspecies", None, {
            "fichero": str(path), **result,
        })
        return result

    def listar_objetos(self) -> list[dict]:
        return self.ejecutar(lambda session: [
            {"id": item.id, "nombre": item.nombre, "categoria": item.categoria,
             "descripcion": item.descripcion, "efecto": item.efecto}
            for item in self.repository.listar_objetos(session)
        ])

    def listar_movimientos(self) -> list[dict]:
        return self.ejecutar(lambda session: [
            {"id": move.id, "nombre": move.nombre, "tipo": move.tipo_elemental,
             "categoria": move.categoria, "potencia": move.potencia,
             "precision": move.precision, "pp": move.pp, "descripcion": move.descripcion}
            for move in self.repository.listar_movimientos(session)
        ])

    def crear_objeto(self, nombre: str, categoria: str | None = None,
                     descripcion: str | None = None, efecto: str | None = None) -> dict:
        self.permisos.exigir_administrador("Añadir objetos al catálogo")
        normalized = self._texto(nombre, "nombre", required=True, max_length=120)
        values = {
            "nombre": normalized,
            "categoria": self._texto(categoria, "categoría", max_length=60),
            "descripcion": self._texto(descripcion, "descripción", max_length=500),
            "efecto": self._texto(efecto, "efecto", max_length=500),
        }
        def operation(session: Session):
            if self.repository.buscar_objeto_nombre(session, normalized):
                raise ValueError(f"Ya existe un objeto llamado '{normalized}'.")
            item = self.repository.crear_objeto(session, **values)
            return {"id": item.id, "nombre": item.nombre}
        result = self.ejecutar(operation, commit=True)
        self.registrar_actividad("ObjetoAñadidoAlCatalogo", "Objeto", result["id"], result)
        return result

    def eliminar_objeto(self, objeto_id: int) -> str:
        self.permisos.exigir_administrador("Eliminar objetos del catálogo")
        def operation(session: Session):
            item = self.repository.buscar_objeto(session, objeto_id)
            if item is None:
                raise ValueError("El objeto seleccionado no existe.")
            name = item.nombre
            self.repository.eliminar_objeto(session, item)
            return name
        name = self.ejecutar(operation, commit=True)
        self.registrar_actividad("ObjetoEliminadoDelCatalogo", "Objeto", objeto_id, {"nombre": name})
        return name

    def crear_movimiento(self, nombre: str, tipo: str, categoria: str | None = None,
                         potencia=None, precision=None, pp=None, descripcion: str | None = None) -> dict:
        self.permisos.exigir_administrador("Añadir movimientos al catálogo")
        normalized = self._texto(nombre, "nombre", required=True, max_length=120)
        elemental = self._texto(tipo, "tipo elemental", required=True, max_length=30)
        values = {
            "nombre": normalized,
            "tipo_elemental": elemental,
            "categoria": self._texto(categoria, "categoría", max_length=40),
            "potencia": self._optional_int(potencia, "Potencia"),
            "precision": self._optional_int(precision, "Precisión", 0, 100),
            "pp": self._optional_int(pp, "PP"),
            "descripcion": self._texto(descripcion, "descripción", max_length=1000),
        }
        def operation(session: Session):
            if self.repository.buscar_movimiento_nombre(session, normalized):
                raise ValueError(f"Ya existe un movimiento llamado '{normalized}'.")
            move = self.repository.crear_movimiento(session, **values)
            return {"id": move.id, "nombre": move.nombre}
        result = self.ejecutar(operation, commit=True)
        self.registrar_actividad("MovimientoAñadidoAlCatalogo", "Movimiento", result["id"], result)
        return result

    def eliminar_movimiento(self, movimiento_id: int) -> str:
        self.permisos.exigir_administrador("Eliminar movimientos del catálogo")
        def operation(session: Session):
            move = self.repository.buscar_movimiento(session, movimiento_id)
            if move is None:
                raise ValueError("El movimiento seleccionado no existe.")
            name = move.nombre
            self.repository.eliminar_movimiento(session, move)
            return name
        name = self.ejecutar(operation, commit=True)
        self.registrar_actividad("MovimientoEliminadoDelCatalogo", "Movimiento", movimiento_id, {"nombre": name})
        return name
