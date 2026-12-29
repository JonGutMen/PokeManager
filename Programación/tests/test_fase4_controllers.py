"""Pruebas de los repositorios y controladores de la Fase 4."""

import pytest
from sqlalchemy import create_engine, func, select, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from controllers import EntrenadorController, EquipoController, PokemonController
from database.base import Base
from database.models import Entrenador, Equipo, EspeciePokemon, PokemonConfigurado


@pytest.fixture()
def session_factory():
    engine = create_engine("sqlite:///:memory:", future=True)

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    yield factory
    engine.dispose()


def seed_species(session_factory):
    with session_factory() as session:
        session.add_all([
            EspeciePokemon(
                num_pokedex=25, nombre="Pikachu", tipo1="Eléctrico",
                hp=35, ataque=55, defensa=40, ataque_especial=50,
                defensa_especial=50, velocidad=90,
            ),
            EspeciePokemon(
                num_pokedex=1, nombre="Bulbasaur", tipo1="Planta", tipo2="Veneno",
                hp=45, ataque=49, defensa=49, ataque_especial=65,
                defensa_especial=65, velocidad=45,
            ),
        ])
        session.commit()


def test_trainer_create_list_and_delete_cascades(session_factory):
    trainer_controller = EntrenadorController(session_factory)
    team_controller = EquipoController(session_factory)

    trainer = trainer_controller.crear_entrenador("Ash")
    assert trainer["nombre"] == "Ash"
    team_controller.crear_equipo("Equipo principal", trainer["id"])
    assert trainer_controller.listar_entrenadores()[0]["numero_equipos"] == 1

    trainer_controller.eliminar_entrenador(trainer["id"])
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Entrenador)) == 0
        assert session.scalar(select(func.count()).select_from(Equipo)) == 0


def test_trainer_name_is_required_and_unique(session_factory):
    controller = EntrenadorController(session_factory)
    with pytest.raises(ValueError, match="obligatorio"):
        controller.crear_entrenador("   ")

    controller.crear_entrenador("Misty")
    with pytest.raises(ValueError, match="Ya existe"):
        controller.crear_entrenador("Misty")


def test_team_requires_existing_trainer_and_can_be_deleted(session_factory):
    trainer_controller = EntrenadorController(session_factory)
    team_controller = EquipoController(session_factory)

    with pytest.raises(ValueError, match="no existe"):
        team_controller.crear_equipo("Equipo inválido", 999)

    trainer = trainer_controller.crear_entrenador("Brock")
    team = team_controller.crear_equipo("Roca", trainer["id"])
    assert team["entrenador"] == "Brock"
    assert team_controller.listar_equipos()[0]["numero_pokemon"] == 0
    assert team_controller.eliminar_equipo(team["id"]) == "Roca"
    assert team_controller.listar_equipos() == []


def test_add_remove_pokemon_and_team_capacity(session_factory):
    seed_species(session_factory)
    trainer_controller = EntrenadorController(session_factory)
    team_controller = EquipoController(session_factory)
    pokemon_controller = PokemonController(session_factory)

    trainer = trainer_controller.crear_entrenador("Ash")
    team = team_controller.crear_equipo("Equipo Kanto", trainer["id"])
    species = pokemon_controller.listar_especies()
    pikachu = next(item for item in species if item["nombre"] == "Pikachu")

    added = pokemon_controller.anadir_pokemon(team["id"], pikachu["num_pokedex"], nivel=50)
    assert added["nombre"] == "Pikachu"
    assert pokemon_controller.listar_pokemon_equipo(team["id"])[0]["nivel"] == 50

    removed_name = pokemon_controller.quitar_pokemon(team["id"], added["id"])
    assert removed_name == "Pikachu"
    assert pokemon_controller.listar_pokemon_equipo(team["id"]) == []

    for level in range(1, 7):
        pokemon_controller.anadir_pokemon(team["id"], pikachu["num_pokedex"], nivel=level)

    with pytest.raises(ValueError, match="seis Pokémon"):
        pokemon_controller.anadir_pokemon(team["id"], pikachu["num_pokedex"], nivel=7)

    assert len(pokemon_controller.listar_pokemon_equipo(team["id"])) == 6


def test_cannot_add_unknown_species_or_remove_pokemon_from_wrong_team(session_factory):
    seed_species(session_factory)
    trainer_controller = EntrenadorController(session_factory)
    team_controller = EquipoController(session_factory)
    pokemon_controller = PokemonController(session_factory)

    trainer = trainer_controller.crear_entrenador("Gary")
    first_team = team_controller.crear_equipo("Equipo 1", trainer["id"])
    second_team = team_controller.crear_equipo("Equipo 2", trainer["id"])

    with pytest.raises(ValueError, match="no existe en la Pokédex"):
        pokemon_controller.anadir_pokemon(first_team["id"], 999, 10)

    pikachu = next(item for item in pokemon_controller.listar_especies() if item["nombre"] == "Pikachu")
    pokemon = pokemon_controller.anadir_pokemon(first_team["id"], pikachu["num_pokedex"], 10)
    with pytest.raises(ValueError, match="no pertenece"):
        pokemon_controller.quitar_pokemon(second_team["id"], pokemon["id"])


def test_trainer_delete_cascades_through_team_to_pokemon(session_factory):
    seed_species(session_factory)
    trainer_controller = EntrenadorController(session_factory)
    team_controller = EquipoController(session_factory)
    pokemon_controller = PokemonController(session_factory)

    trainer = trainer_controller.crear_entrenador("Tracey")
    team = team_controller.crear_equipo("Explorador", trainer["id"])
    species = pokemon_controller.listar_especies()[0]
    pokemon_controller.anadir_pokemon(team["id"], species["num_pokedex"], 15)

    trainer_controller.eliminar_entrenador(trainer["id"])

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Entrenador)) == 0
        assert session.scalar(select(func.count()).select_from(Equipo)) == 0
        assert session.scalar(select(func.count()).select_from(PokemonConfigurado)) == 0


def test_team_delete_removes_configured_pokemon(session_factory):
    seed_species(session_factory)
    trainer_controller = EntrenadorController(session_factory)
    team_controller = EquipoController(session_factory)
    pokemon_controller = PokemonController(session_factory)

    trainer = trainer_controller.crear_entrenador("Misty")
    team = team_controller.crear_equipo("Agua y amigos", trainer["id"])
    species = pokemon_controller.listar_especies()[0]
    pokemon_controller.anadir_pokemon(team["id"], species["num_pokedex"], 12)
    team_controller.eliminar_equipo(team["id"])

    with session_factory() as session:
        count = session.scalar(select(func.count()).select_from(PokemonConfigurado))
        assert count == 0
