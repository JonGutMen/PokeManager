"""Agregación de eventos locales para informes semanales de uso."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta, timezone
from typing import Any

from services.servicio_registro_actividad import ServicioRegistroActividad


class ServicioEstadisticas:
    def __init__(self, registro: ServicioRegistroActividad):
        self.registro = registro

    @staticmethod
    def _parse_datetime(value: str) -> datetime | None:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)

    @staticmethod
    def _top(counter: Counter, limit: int = 10) -> list[dict[str, Any]]:
        return [
            {"nombre": name, "usos": count}
            for name, count in counter.most_common(limit)
        ]

    def generar_informe_semanal(
        self,
        fecha_referencia: datetime | None = None,
    ) -> dict[str, Any]:
        """Genera un informe para los siete días anteriores a la fecha de referencia."""
        end = fecha_referencia or datetime.now(timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        end = end.astimezone(timezone.utc)
        start = end - timedelta(days=7)
        return self.generar_informe(start, end)

    def generar_informe(self, inicio: datetime | date, fin: datetime | date) -> dict[str, Any]:
        start = self._as_datetime(inicio, end_of_day=False)
        end = self._as_datetime(fin, end_of_day=True)
        if start > end:
            raise ValueError("La fecha inicial no puede ser posterior a la fecha final.")

        pokemon_counter: Counter[str] = Counter()
        object_counter: Counter[str] = Counter()
        move_counter: Counter[str] = Counter()
        actions_counter: Counter[str] = Counter()
        role_counter: Counter[str] = Counter()
        filtered: list[dict[str, Any]] = []

        for event in self.registro.leer_eventos():
            timestamp = self._parse_datetime(event.get("fecha_hora", ""))
            if timestamp is None or not start <= timestamp <= end:
                continue
            filtered.append(event)
            action = str(event.get("accion", ""))
            details = event.get("detalles") or {}
            if not isinstance(details, dict):
                details = {}
            actions_counter[action] += 1
            role_counter[str(event.get("rol", "Desconocido"))] += 1

            if action in {"PokemonAñadidoAEquipo", "PokemonConfiguracionActualizada", "FichaPokemonConsultada"}:
                name = details.get("pokemon_nombre") or details.get("nombre")
                if not name and details.get("num_pokedex") is not None:
                    name = f"N.º {details['num_pokedex']}"
                if name:
                    pokemon_counter[str(name)] += 1

            if action == "ObjetoEquipado":
                name = details.get("objeto_nombre") or details.get("nombre")
                if name:
                    object_counter[str(name)] += 1

            if action == "MovimientoEquipado":
                name = details.get("movimiento_nombre") or details.get("nombre")
                if name:
                    move_counter[str(name)] += 1

        return {
            "inicio": start.isoformat(),
            "fin": end.isoformat(),
            "total_eventos": len(filtered),
            "eventos_por_accion": dict(actions_counter),
            "eventos_por_rol": dict(role_counter),
            "pokemon_mas_usados": self._top(pokemon_counter),
            "objetos_mas_usados": self._top(object_counter),
            "movimientos_mas_usados": self._top(move_counter),
        }

    @staticmethod
    def _as_datetime(value: datetime | date, *, end_of_day: bool) -> datetime:
        if isinstance(value, datetime):
            result = value
        elif isinstance(value, date):
            result = datetime.combine(
                value,
                datetime.max.time() if end_of_day else datetime.min.time(),
                tzinfo=timezone.utc,
            )
        else:
            raise TypeError("Las fechas deben ser objetos date o datetime.")
        if result.tzinfo is None:
            result = result.replace(tzinfo=timezone.utc)
        return result.astimezone(timezone.utc)
