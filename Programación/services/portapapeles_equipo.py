"""Portapapeles temporal en memoria para copiar y pegar equipos completos."""

from __future__ import annotations

from copy import deepcopy
from typing import Any


class PortapapelesEquipo:
    """Mantiene una instantánea independiente de un equipo durante la sesión."""

    def __init__(self) -> None:
        self._snapshot: dict[str, Any] | None = None

    @property
    def tiene_equipo(self) -> bool:
        return self._snapshot is not None

    def guardar(self, snapshot: dict[str, Any]) -> None:
        if not isinstance(snapshot, dict) or "pokemon" not in snapshot:
            raise ValueError("La copia del equipo no tiene un formato válido.")
        self._snapshot = deepcopy(snapshot)

    def obtener(self) -> dict[str, Any] | None:
        return deepcopy(self._snapshot) if self._snapshot is not None else None

    def resumen(self) -> dict[str, Any] | None:
        if self._snapshot is None:
            return None
        return {
            "equipo_id": self._snapshot.get("equipo_id"),
            "nombre": self._snapshot.get("nombre", "Equipo"),
            "entrenador_id": self._snapshot.get("entrenador_id"),
            "numero_pokemon": len(self._snapshot.get("pokemon", [])),
        }

    def limpiar(self) -> None:
        self._snapshot = None
