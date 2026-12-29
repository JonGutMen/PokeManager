"""Pruebas de importación de habilidades desde formatos CSV/JSON habituales."""

import csv
import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.base import Base
from database.import_catalog import import_species
from database.models import EspeciePokemon


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        yield db
    engine.dispose()


def _stats():
    return {
        "hp": 35, "ataque": 55, "defensa": 40,
        "ataque_especial": 50, "defensa_especial": 50, "velocidad": 90,
    }


def test_imports_individual_ability_columns_with_spaces(session, tmp_path):
    csv_path = tmp_path / "species_columns.csv"
    fields = [
        "num_pokedex", "nombre", "tipo1", "habilidad 1", "Ability 2",
        "Hidden Ability", "generacion", "hp", "ataque", "defensa",
        "ataque_especial", "defensa_especial", "velocidad",
    ]
    row = {
        "num_pokedex": 25, "nombre": "Pikachu", "tipo1": "Eléctrico",
        "habilidad 1": "Estática", "Ability 2": "Pararrayos",
        "Hidden Ability": "Electricidad Estática", "generacion": 1, **_stats(),
    }
    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerow(row)

    assert import_species(session, csv_path) == (1, 0)
    species = session.get(EspeciePokemon, 25)
    assert species is not None
    assert species.habilidad1 == "Estática"
    assert species.habilidad2 == "Pararrayos"
    assert species.habilidad_oculta == "Electricidad Estática"


def test_imports_pokeapi_abilities_array_from_json(session, tmp_path):
    json_path = tmp_path / "species_api.json"
    payload = [{
        "num_pokedex": 25,
        "nombre": "Pikachu",
        "tipo1": "Eléctrico",
        "generacion": 1,
        "stats": _stats(),
        "abilities": [
            {"ability": {"name": "static"}, "is_hidden": False, "slot": 1},
            {"ability": {"name": "lightning-rod"}, "is_hidden": False, "slot": 2},
            {"ability": {"name": "surge-surfer"}, "is_hidden": True, "slot": 3},
        ],
    }]
    json_path.write_text(json.dumps(payload), encoding="utf-8")

    assert import_species(session, json_path) == (1, 0)
    species = session.get(EspeciePokemon, 25)
    assert species is not None
    assert species.habilidad1 == "static"
    assert species.habilidad2 == "lightning-rod"
    assert species.habilidad_oculta == "surge-surfer"


def test_reimport_updates_abilities_of_existing_species(session, tmp_path):
    csv_path = tmp_path / "species_update.csv"
    fields = [
        "num_pokedex", "nombre", "tipo1", "habilidad1", "habilidad2",
        "habilidad_oculta", "generacion", "hp", "ataque", "defensa",
        "ataque_especial", "defensa_especial", "velocidad",
    ]
    def write_row(ability1):
        with csv_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerow({
                "num_pokedex": 25, "nombre": "Pikachu", "tipo1": "Eléctrico",
                "habilidad1": ability1, "habilidad2": "Pararrayos",
                "habilidad_oculta": "Electricidad Estática", "generacion": 1, **_stats(),
            })

    write_row("Estática")
    assert import_species(session, csv_path) == (1, 0)
    write_row("Electricidad Estática")
    assert import_species(session, csv_path) == (0, 1)
    species = session.get(EspeciePokemon, 25)
    assert species.habilidad1 == "Electricidad Estática"
