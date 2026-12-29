"""Importa catálogos locales CSV/JSON en SQLite.

Ejemplo:
  python -m database.import_catalog --especies catalogos/especies.json \
      --movimientos catalogos/movimientos.csv --objetos catalogos/objetos.json \
      --aprendizajes catalogos/aprendizajes.csv

Los ficheros de compatibilidad se importan después de especies y movimientos.
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import init_db, session_scope
from database.models import (
    AprendizajeMovimiento,
    EspeciePokemon,
    Movimiento,
    Objeto,
)


NULL_VALUES = {"", "null", "none", "nil", "n/a", "na"}
STAT_ALIASES = {
    "hp": ("hp", "vida", "ps"),
    "ataque": ("ataque", "attack", "atk"),
    "defensa": ("defensa", "defense", "def"),
    "ataque_especial": ("ataque_especial", "special_attack", "specialattack", "sp_atk", "spatk", "ataqueespecial"),
    "defensa_especial": ("defensa_especial", "special_defense", "specialdefense", "sp_def", "spdef", "defensaespecial"),
    "velocidad": ("velocidad", "speed", "spe"),
}


def _normalizar_clave(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return "".join(char.lower() for char in text if char.isalnum())


def _normalizar_registro(record: dict[str, Any]) -> dict[str, Any]:
    return {_normalizar_clave(key): value for key, value in record.items()}


def _get(record: dict[str, Any], *names: str, default: Any = None) -> Any:
    normalized = _normalizar_registro(record)
    for name in names:
        key = _normalizar_clave(name)
        if key in normalized:
            value = normalized[key]
            if value is None or (isinstance(value, str) and value.strip().lower() in NULL_VALUES):
                continue
            return value
    return default


def _to_int(value: Any, field: str, *, optional: bool = False) -> int | None:
    if value is None:
        if optional:
            return None
        raise ValueError(f"Falta el campo obligatorio '{field}'.")
    try:
        # CSV suele producir cadenas; también aceptamos valores numéricos JSON.
        number = float(value)
        if not number.is_integer():
            raise ValueError
        return int(number)
    except (TypeError, ValueError):
        raise ValueError(f"El campo '{field}' debe ser un número entero; recibido: {value!r}.") from None


def _to_text(value: Any, field: str, *, optional: bool = False) -> str | None:
    if value is None:
        if optional:
            return None
        raise ValueError(f"Falta el campo obligatorio '{field}'.")
    result = str(value).strip()
    if not result:
        if optional:
            return None
        raise ValueError(f"El campo obligatorio '{field}' no puede estar vacío.")
    return result


def _read_records(path: str | Path, collection_name: str) -> list[dict[str, Any]]:
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"No existe el fichero de catálogo: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix == ".json":
        with file_path.open("r", encoding="utf-8-sig") as file:
            payload = json.load(file)
        if isinstance(payload, dict):
            normalized = _normalizar_registro(payload)
            collection_key = _normalizar_clave(collection_name)
            payload = normalized.get(collection_key)
        if not isinstance(payload, list):
            raise ValueError(
                f"'{file_path}' debe contener una lista JSON o un objeto con la lista '{collection_name}'."
            )
        records = payload
    elif suffix == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as file:
            records = list(csv.DictReader(file))
    else:
        raise ValueError(f"Formato no admitido para '{file_path}'. Utiliza CSV o JSON.")

    if not all(isinstance(record, dict) for record in records):
        raise ValueError(f"Todos los elementos de '{file_path}' deben ser objetos/registros.")
    return records


ABILITY_FIELD_ALIASES = {
    "habilidad1": (
        "habilidad1", "habilidad_1", "habilidad 1", "habilidad_principal",
        "habilidad_primaria", "ability1", "ability_1", "ability 1",
        "ability1_name", "ability_1_name", "primary_ability", "ability_primary",
        "ability", "habilidad",
    ),
    "habilidad2": (
        "habilidad2", "habilidad_2", "habilidad 2", "habilidad_secundaria",
        "habilidad_secundaria_1", "ability2", "ability_2", "ability 2",
        "ability2_name", "ability_2_name", "secondary_ability", "ability_secondary",
    ),
    "habilidad_oculta": (
        "habilidad_oculta", "habilidad oculta", "habilidad_oculta_nombre",
        "hidden_ability", "hiddenability", "ability_hidden", "ability_hidden_name",
        "hidden ability", "habilidad_escondida",
    ),
}


def _ability_text(value: Any) -> str | None:
    """Extrae un nombre de habilidad de una cadena o de un objeto tipo API."""
    if value is None:
        return None
    if isinstance(value, dict):
        nested = value.get("name") or value.get("nombre") or value.get("ability") or value.get("habilidad")
        if isinstance(nested, dict):
            nested = nested.get("name") or nested.get("nombre")
        value = nested
    if isinstance(value, (str, int, float)):
        result = str(value).strip()
        return result or None
    return None


def _parse_ability_collection(value: Any) -> dict[str, str | None]:
    """Interpreta columnas compuestas `abilities`/`habilidades`.

    Admite listas sencillas (JSON o representación Python) y la estructura
    habitual de PokéAPI: {ability: {name: ...}, is_hidden: bool, slot: int}.
    En listas sencillas, los dos primeros nombres se consideran habilidades
    normales; no se adivina cuál es oculta si el origen no lo especifica.
    """
    result: dict[str, str | None] = {
        "habilidad1": None,
        "habilidad2": None,
        "habilidad_oculta": None,
    }
    if value is None:
        return result

    parsed = value
    if isinstance(parsed, str):
        raw = parsed.strip()
        if not raw:
            return result
        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            try:
                parsed = ast.literal_eval(raw)
            except (ValueError, SyntaxError):
                cleaned = raw.strip("[](){}")
                parsed = [part.strip().strip("'\" ") for part in re.split(r"[;,|]", cleaned)]

    # Algunos JSON agrupan la lista bajo la clave abilities/habilidades.
    if isinstance(parsed, dict):
        nested_list = parsed.get("abilities") or parsed.get("habilidades")
        if isinstance(nested_list, list):
            parsed = nested_list
        elif any(key in parsed for key in ("ability", "name", "nombre", "habilidad")):
            parsed = [parsed]
        else:
            # Formato de diccionario {primary: ..., secondary: ..., hidden: ...}.
            for target, aliases in {
                "habilidad1": ("primary", "normal", "habilidad1", "ability1"),
                "habilidad2": ("secondary", "habilidad2", "ability2"),
                "habilidad_oculta": ("hidden", "hidden_ability", "habilidad_oculta"),
            }.items():
                for alias in aliases:
                    if alias in parsed:
                        result[target] = _ability_text(parsed[alias])
                        break
            return result

    if isinstance(parsed, str):
        parsed = [parsed]
    if not isinstance(parsed, list):
        return result

    normal_abilities: list[tuple[int | None, str]] = []
    for item in parsed:
        hidden = False
        slot: int | None = None
        if isinstance(item, dict):
            hidden_raw = item.get("is_hidden", item.get("hidden", item.get("oculta", False)))
            hidden = hidden_raw is True or str(hidden_raw).strip().lower() in {"1", "true", "yes", "si", "sí"}
            try:
                slot = int(item.get("slot")) if item.get("slot") is not None else None
            except (TypeError, ValueError):
                slot = None
            ability_value = item.get("ability", item.get("habilidad", item.get("name", item.get("nombre"))))
            name = _ability_text(ability_value)
        else:
            name = _ability_text(item)
        if not name:
            continue
        if hidden:
            result["habilidad_oculta"] = name
        else:
            normal_abilities.append((slot, name))

    # Prioriza los slots explícitos de PokéAPI y completa con el orden de la lista.
    for slot, name in normal_abilities:
        if slot == 1 and result["habilidad1"] is None:
            result["habilidad1"] = name
        elif slot == 2 and result["habilidad2"] is None:
            result["habilidad2"] = name
    remaining = [name for slot, name in normal_abilities if slot not in (1, 2)]
    for name in remaining:
        if result["habilidad1"] is None:
            result["habilidad1"] = name
        elif result["habilidad2"] is None:
            result["habilidad2"] = name
    # Si el array trae slots 1/2 sin un slot explícito pero no hay otros valores,
    # rellena las posiciones que aún estén vacías manteniendo el orden original.
    for _slot, name in normal_abilities:
        if name in (result["habilidad1"], result["habilidad2"]):
            continue
        if result["habilidad1"] is None:
            result["habilidad1"] = name
        elif result["habilidad2"] is None:
            result["habilidad2"] = name
    return result


def _species_abilities(record: dict[str, Any]) -> dict[str, str | None]:
    """Obtiene habilidades desde columnas individuales o una columna compuesta."""
    combined = _get(record, "habilidades", "abilities", "ability_list", "lista_habilidades")
    values = _parse_ability_collection(combined)

    # Las columnas individuales tienen prioridad sobre la lista compuesta.
    for field, aliases in ABILITY_FIELD_ALIASES.items():
        explicit = _ability_text(_get(record, *aliases))
        if explicit:
            values[field] = explicit
    return values


def _species_stats(record: dict[str, Any], row_number: int) -> dict[str, int]:
    stats_container = _get(record, "estadisticasBase", "estadisticas_base", "base_stats", "stats")
    if isinstance(stats_container, str):
        try:
            stats_container = json.loads(stats_container)
        except json.JSONDecodeError:
            raise ValueError(f"Fila {row_number}: 'estadisticasBase' debe ser un JSON válido.") from None

    if isinstance(stats_container, list):
        if len(stats_container) != 6:
            raise ValueError(
                f"Fila {row_number}: 'estadisticasBase' debe tener 6 valores en orden "
                "HP, Ataque, Defensa, Ataque Especial, Defensa Especial y Velocidad."
            )
        stats_source = dict(zip(("hp", "ataque", "defensa", "ataque_especial", "defensa_especial", "velocidad"), stats_container))
    elif isinstance(stats_container, dict):
        stats_source = stats_container
    else:
        stats_source = record

    stats: dict[str, int] = {}
    for target, aliases in STAT_ALIASES.items():
        value = _get(stats_source, *aliases)
        if value is None:
            raise ValueError(f"Fila {row_number}: falta la estadística base '{target}'.")
        stats[target] = _to_int(value, target)  # type: ignore[assignment]
        if stats[target] < 0:
            raise ValueError(f"Fila {row_number}: '{target}' no puede ser negativa.")
    return stats


def import_species(session: Session, path: str | Path) -> tuple[int, int]:
    records = _read_records(path, "especies")
    created = updated = 0
    for row_number, record in enumerate(records, start=2):
        try:
            num_pokedex = _to_int(_get(record, "num_pokedex", "numPokedex", "pokedex_number"), "num_pokedex")
            nombre = _to_text(_get(record, "nombre", "name"), "nombre")
            tipo1 = _to_text(_get(record, "tipo1", "type1", "type"), "tipo1")
            if num_pokedex <= 0:
                raise ValueError("'num_pokedex' debe ser mayor que cero.")
            stats = _species_stats(record, row_number)
            abilities = _species_abilities(record)
            values = {
                "nombre": nombre,
                "especie": _to_text(_get(record, "especie", "genus", "categoria_especie"), "especie", optional=True),
                "tipo1": tipo1,
                "tipo2": _to_text(_get(record, "tipo2", "type2"), "tipo2", optional=True),
                **abilities,
                "generacion": _to_int(_get(record, "generacion", "generation"), "generacion", optional=True),
                **stats,
            }
            obj = session.scalar(select(EspeciePokemon).where(EspeciePokemon.num_pokedex == num_pokedex))
            if obj is None:
                obj = EspeciePokemon(num_pokedex=num_pokedex, **values)
                session.add(obj)
                created += 1
            else:
                for key, value in values.items():
                    setattr(obj, key, value)
                updated += 1
        except ValueError as exc:
            raise ValueError(f"{path}, registro {row_number}: {exc}") from exc
    session.flush()
    return created, updated


def import_moves(session: Session, path: str | Path) -> tuple[int, int]:
    records = _read_records(path, "movimientos")
    created = updated = 0
    for row_number, record in enumerate(records, start=2):
        try:
            nombre = _to_text(_get(record, "nombre", "name"), "nombre")
            tipo = _to_text(_get(record, "tipo_elemental", "tipoElemental", "type", "type_name"), "tipo_elemental")
            external_id = _to_int(_get(record, "id_externo", "idExterno", "move_id", "id"), "id_externo", optional=True)
            values = {
                "nombre": nombre,
                "tipo_elemental": tipo,
                "categoria": _to_text(_get(record, "categoria", "damage_class"), "categoria", optional=True),
                "potencia": _to_int(_get(record, "potencia", "power"), "potencia", optional=True),
                "precision": _to_int(_get(record, "precision", "accuracy"), "precision", optional=True),
                "pp": _to_int(_get(record, "pp"), "pp", optional=True),
                "descripcion": _to_text(_get(record, "descripcion", "description", "effect"), "descripcion", optional=True),
            }
            obj = None
            if external_id is not None:
                obj = session.scalar(select(Movimiento).where(Movimiento.id_externo == external_id))
            if obj is None:
                obj = session.scalar(select(Movimiento).where(Movimiento.nombre == nombre))
            if obj is None:
                obj = Movimiento(id_externo=external_id, **values)
                session.add(obj)
                created += 1
            else:
                obj.id_externo = external_id if external_id is not None else obj.id_externo
                for key, value in values.items():
                    setattr(obj, key, value)
                updated += 1
        except ValueError as exc:
            raise ValueError(f"{path}, registro {row_number}: {exc}") from exc
    session.flush()
    return created, updated


def import_items(session: Session, path: str | Path) -> tuple[int, int]:
    records = _read_records(path, "objetos")
    created = updated = 0
    for row_number, record in enumerate(records, start=2):
        try:
            nombre = _to_text(_get(record, "nombre", "name"), "nombre")
            values = {
                "descripcion": _to_text(_get(record, "descripcion", "description"), "descripcion", optional=True),
                "efecto": _to_text(_get(record, "efecto", "effect"), "efecto", optional=True),
                "categoria": _to_text(_get(record, "categoria", "category"), "categoria", optional=True),
            }
            obj = session.scalar(select(Objeto).where(Objeto.nombre == nombre))
            if obj is None:
                session.add(Objeto(nombre=nombre, **values))
                created += 1
            else:
                for key, value in values.items():
                    setattr(obj, key, value)
                updated += 1
        except ValueError as exc:
            raise ValueError(f"{path}, registro {row_number}: {exc}") from exc
    session.flush()
    return created, updated


def import_learning(session: Session, path: str | Path) -> tuple[int, int]:
    """Carga relaciones especie-movimiento. Requiere que ambos catálogos estén cargados."""
    records = _read_records(path, "aprendizajes")
    created = existing = 0
    for row_number, record in enumerate(records, start=2):
        try:
            num_pokedex = _to_int(_get(record, "num_pokedex", "numPokedex", "pokedex_number"), "num_pokedex")
            species = session.scalar(select(EspeciePokemon).where(EspeciePokemon.num_pokedex == num_pokedex))
            if species is None:
                raise ValueError(f"no existe la especie con número de Pokédex {num_pokedex}; importa primero las especies.")

            move_external_id = _to_int(_get(record, "movimiento_id_externo", "id_externo", "move_id", "id_movimiento"), "movimiento_id_externo", optional=True)
            move_name = _to_text(_get(record, "movimiento_nombre", "nombre_movimiento", "move_name", "movimiento"), "movimiento_nombre", optional=True)
            if move_external_id is None and move_name is None:
                raise ValueError("indica 'movimiento_id_externo' o 'movimiento_nombre'.")

            movement = None
            if move_external_id is not None:
                movement = session.scalar(select(Movimiento).where(Movimiento.id_externo == move_external_id))
            if movement is None and move_name is not None:
                movement = session.scalar(select(Movimiento).where(Movimiento.nombre == move_name))
            if movement is None:
                raise ValueError("no se ha encontrado el movimiento; importa primero el catálogo de movimientos.")

            relation = session.get(AprendizajeMovimiento, (species.num_pokedex, movement.id))
            if relation is None:
                session.add(AprendizajeMovimiento(num_pokedex=species.num_pokedex, movimiento_id=movement.id))
                created += 1
            else:
                existing += 1
        except ValueError as exc:
            raise ValueError(f"{path}, registro {row_number}: {exc}") from exc
    session.flush()
    return created, existing


def _add_result(label: str, counts: tuple[int, int]) -> None:
    created, updated = counts
    print(f"{label}: {created} nuevos; {updated} actualizados/ya existentes.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Importa catálogos CSV/JSON en la base SQLite de PokéManager.")
    parser.add_argument("--especies", help="Ruta del catálogo de especies (CSV o JSON).")
    parser.add_argument("--movimientos", help="Ruta del catálogo de movimientos (CSV o JSON).")
    parser.add_argument("--objetos", help="Ruta del catálogo de objetos (CSV o JSON).")
    parser.add_argument("--aprendizajes", help="Relaciones especie-movimiento (CSV o JSON).")
    args = parser.parse_args()

    if not any((args.especies, args.movimientos, args.objetos, args.aprendizajes)):
        parser.error("indica al menos uno de estos argumentos: --especies, --movimientos, --objetos o --aprendizajes")

    try:
        init_db()
        with session_scope() as session:
            # Una única transacción: si una importación falla, se revierte el lote completo.
            if args.especies:
                _add_result("Especies", import_species(session, args.especies))
            if args.movimientos:
                _add_result("Movimientos", import_moves(session, args.movimientos))
            if args.objetos:
                _add_result("Objetos", import_items(session, args.objetos))
            if args.aprendizajes:
                _add_result("Compatibilidades", import_learning(session, args.aprendizajes))
        print("Importación finalizada correctamente.")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}")
        print("No se han guardado cambios del lote que ha fallado.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
