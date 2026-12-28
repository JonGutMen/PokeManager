"""Cálculo de estadísticas para el perfil estándar de tercera generación en adelante."""

from __future__ import annotations

from collections.abc import Mapping

from services.validador_configuracion import NATURALEZAS, STAT_KEYS


class CalculadoraEstadisticas:
    """Calcula estadísticas finales con fórmulas Gen III+.

    Fórmula HP: floor(((2*Base + IV + floor(EV/4))*Nivel)/100) + Nivel + 10.
    Otras: floor((floor(((2*Base + IV + floor(EV/4))*Nivel)/100) + 5) * Naturaleza).

    No implementa reglas especiales específicas de especies/formas ni los sistemas
    de generaciones I-II. El perfil utilizado se indica en el archivo de reglas.
    """

    @staticmethod
    def calcular(
        estadisticas_base: Mapping[str, int],
        ivs: Mapping[str, int],
        evs: Mapping[str, int],
        nivel: int,
        naturaleza: str | None = None,
    ) -> dict[str, int]:
        if naturaleza and naturaleza not in NATURALEZAS:
            raise ValueError(f"Naturaleza no reconocida: {naturaleza}")
        boosted, hindered = NATURALEZAS.get(naturaleza or "Fuerte", (None, None))
        result: dict[str, int] = {}
        for stat in STAT_KEYS:
            base = int(estadisticas_base[stat])
            iv = int(ivs[stat])
            ev = int(evs[stat])
            core = ((2 * base + iv + (ev // 4)) * nivel) // 100
            if stat == "hp":
                value = core + nivel + 10
            else:
                value = core + 5
                if stat == boosted:
                    value = (value * 110) // 100
                elif stat == hindered:
                    value = (value * 90) // 100
            result[stat] = value
        return result
