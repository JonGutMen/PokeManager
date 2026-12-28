"""Validación de los campos configurables de un Pokémon."""

from __future__ import annotations

from collections.abc import Mapping

from services.reglas_juego import ReglasJuego


STAT_KEYS = (
    "hp", "ataque", "defensa", "ataque_especial", "defensa_especial", "velocidad"
)

NATURALEZAS = {
    "Fuerte": (None, None),
    "Huraña": ("ataque", "defensa"),
    "Audaz": ("ataque", "velocidad"),
    "Firme": ("ataque", "ataque_especial"),
    "Pícara": ("ataque", "defensa_especial"),
    "Osada": ("defensa", "ataque"),
    "Dócil": (None, None),
    "Plácida": ("defensa", "velocidad"),
    "Agitada": ("defensa", "ataque_especial"),
    "Floja": ("defensa", "defensa_especial"),
    "Modesta": ("ataque_especial", "ataque"),
    "Afable": ("ataque_especial", "defensa"),
    "Mansa": ("ataque_especial", "velocidad"),
    "Alocada": ("ataque_especial", "defensa_especial"),
    "Serena": ("defensa_especial", "ataque"),
    "Amable": ("defensa_especial", "defensa"),
    "Grosera": ("defensa_especial", "velocidad"),
    "Cauta": ("defensa_especial", "ataque_especial"),
    "Miedosa": ("velocidad", "ataque"),
    "Activa": ("velocidad", "defensa"),
    "Alegre": ("velocidad", "ataque_especial"),
    "Ingenua": ("velocidad", "defensa_especial"),
    "Seria": (None, None),
    "Rara": (None, None),
    "Tímida": (None, None),
}


class ValidadorConfiguracion:
    def __init__(self, reglas: ReglasJuego | None = None):
        self.reglas = reglas or ReglasJuego()

    @staticmethod
    def _integer(value: object, label: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{label} debe ser un número entero.")
        return value

    def validar_nivel(self, nivel: object) -> int:
        value = self._integer(nivel, "El nivel")
        if not self.reglas.nivel_minimo <= value <= self.reglas.nivel_maximo:
            raise ValueError(
                f"El nivel debe estar entre {self.reglas.nivel_minimo} y {self.reglas.nivel_maximo}."
            )
        return value

    def validar_habilidad(self, habilidad: object) -> str | None:
        if habilidad is None:
            return None
        if not isinstance(habilidad, str):
            raise ValueError("La habilidad debe ser texto.")
        value = habilidad.strip()
        if len(value) > 100:
            raise ValueError("La habilidad no puede superar los 100 caracteres.")
        return value or None

    def validar_naturaleza(self, naturaleza: object) -> str | None:
        if naturaleza in (None, ""):
            return None
        if not isinstance(naturaleza, str) or naturaleza not in NATURALEZAS:
            raise ValueError("Selecciona una naturaleza válida del catálogo.")
        return naturaleza

    def validar_vector(self, values: object, label: str, minimum: int, maximum: int) -> dict[str, int]:
        if not isinstance(values, Mapping):
            raise ValueError(f"Los valores de {label} deben proporcionarse como un diccionario.")
        result: dict[str, int] = {}
        for key in STAT_KEYS:
            value = self._integer(values.get(key, 0), f"{label} de {key}")
            if not minimum <= value <= maximum:
                raise ValueError(f"{label.upper()} de {key} debe estar entre {minimum} y {maximum}.")
            result[key] = value
        return result

    def validar_ivs(self, values: object) -> dict[str, int]:
        return self.validar_vector(
            values, "IV", self.reglas.iv_minimo, self.reglas.iv_maximo
        )

    def validar_evs(self, values: object) -> dict[str, int]:
        result = self.validar_vector(
            values, "EV", 0, self.reglas.ev_maximo_estadistica
        )
        total = sum(result.values())
        if total > self.reglas.ev_maximo_total:
            raise ValueError(
                f"La suma de EV es {total}; el máximo configurado es {self.reglas.ev_maximo_total}."
            )
        return result

    def validar_configuracion(self, data: Mapping[str, object]) -> dict:
        return {
            "nivel": self.validar_nivel(data.get("nivel", 1)),
            "habilidad": self.validar_habilidad(data.get("habilidad")),
            "naturaleza": self.validar_naturaleza(data.get("naturaleza")),
            "ivs": self.validar_ivs(data.get("ivs", {})),
            "evs": self.validar_evs(data.get("evs", {})),
        }
