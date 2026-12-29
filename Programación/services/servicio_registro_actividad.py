"""Registro local de actividad en formato JSON Lines (un evento por línea)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ACTIVITY_PATH = PROJECT_ROOT / "data" / "activity.jsonl"


class ServicioRegistroActividad:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path is not None else DEFAULT_ACTIVITY_PATH

    def registrar_evento(
        self,
        *,
        rol: str,
        accion: str,
        tipo_entidad: str,
        entidad_id: int | str | None = None,
        detalles: dict[str, Any] | None = None,
        fecha_hora: datetime | None = None,
    ) -> dict[str, Any]:
        timestamp = fecha_hora or datetime.now(timezone.utc)
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        event = {
            "fecha_hora": timestamp.astimezone(timezone.utc).isoformat(),
            "rol": rol,
            "accion": accion,
            "tipo_entidad": tipo_entidad,
            "entidad_id": entidad_id,
            "detalles": detalles or {},
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
        return event

    def leer_eventos(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        events: list[dict[str, Any]] = []
        with self.path.open("r", encoding="utf-8-sig") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    # Un registro corrupto no debe impedir consultar el resto del fichero.
                    continue
                if isinstance(event, dict) and event.get("fecha_hora") and event.get("accion"):
                    events.append(event)
        return events

    def ultimos_eventos(self, limite: int = 8) -> list[dict[str, Any]]:
        if limite <= 0:
            return []
        return list(reversed(self.leer_eventos()[-limite:]))
