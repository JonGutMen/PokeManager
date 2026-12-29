"""Reglas de juego configurables para validar y calcular estadísticas.

La documentación de PokéManager no fija una generación concreta ni el límite EV.
El perfil incluido es una configuración inicial habitual para juegos de tercera
generación en adelante y se puede ajustar desde config/reglas_juego.json.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ReglasJuego:
    perfil_formula: str = "gen3_plus"
    nivel_minimo: int = 1
    nivel_maximo: int = 100
    iv_minimo: int = 0
    iv_maximo: int = 31
    ev_maximo_total: int = 510
    ev_maximo_estadistica: int = 252

    def __post_init__(self) -> None:
        if self.perfil_formula != "gen3_plus":
            raise ValueError(
                "Perfil de cálculo no admitido. Actualmente se implementa 'gen3_plus'."
            )
        if self.nivel_minimo < 1 or self.nivel_maximo < self.nivel_minimo:
            raise ValueError("El intervalo de niveles configurado no es válido.")
        if self.iv_minimo < 0 or self.iv_maximo < self.iv_minimo:
            raise ValueError("El intervalo de IV configurado no es válido.")
        if self.ev_maximo_total < 0 or self.ev_maximo_estadistica < 0:
            raise ValueError("Los límites de EV no pueden ser negativos.")


def cargar_reglas(path: str | Path | None = None) -> ReglasJuego:
    """Carga reglas desde JSON; usa los valores predeterminados si no existe archivo."""
    if path is None:
        path = Path(__file__).resolve().parents[1] / "config" / "reglas_juego.json"
    file_path = Path(path)
    if not file_path.exists():
        return ReglasJuego()
    try:
        raw = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No se pudieron leer las reglas de juego: {exc}") from exc
    allowed = {
        "perfil_formula", "nivel_minimo", "nivel_maximo", "iv_minimo", "iv_maximo",
        "ev_maximo_total", "ev_maximo_estadistica",
    }
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"Propiedades desconocidas en reglas_juego.json: {', '.join(sorted(unknown))}")
    return ReglasJuego(**raw)
