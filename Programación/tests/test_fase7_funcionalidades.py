"""Pruebas de copia de equipos, filtrado y comparación (Fase 7)."""

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from controllers import EntrenadorController, EquipoController, PokemonController
from database.base import Base
from database.models import (
    AprendizajeMovimiento,
    EspeciePokemon,
    Entrenador,
    Equipo,
    Movimiento,
    MovimientoEquipado,
    Objeto,
    PokemonConfigurado,
)
from services.portapapeles_equipo import PortapapelesEquipo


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


def seed_phase7(session_factory):
    with session_factory() as session:
        pikachu = EspeciePokemon(
            num_pokedex=25, nombre="Pikachu", tipo1="Eléctrico", generacion=1,
            habilidad1="Estática", hp=35, ataque=55, defensa=40,
            ataque_especial=50, defensa_especial=50, velocidad=90,
        )
        bulbasaur = EspeciePokemon(
            num_pokedex=1, nombre="Bulbasaur", tipo1="Planta", tipo2="Veneno", generacion=1,
            hp=45, ataque=49, defensa=49, ataque_especial=65,
            defensa_especial=65, velocidad=45,
        )
        charmander = EspeciePokemon(
            num_pokedex=4, nombre="Charmander", tipo1="Fuego", generacion=1,
            hp=39, ataque=52, defensa=43, ataque_especial=60,
            defensa_especial=50, velocidad=65,
        )
        trainer_a = Entrenador(nombre="Ash")
        trainer_b = Entrenador(nombre="Misty")
        session.add_all([pikachu, bulbasaur, charmander, trainer_a, trainer_b])
        session.flush()
        team = Equipo(nombre="Equipo Kanto", entrenador_id=trainer_a.id)
        ball = Objeto(nombre="Bola Luminosa", categoria="Mejora")
        thunder = Movimiento(nombre="Rayo", tipo_elemental="Eléctrico", categoria="Especial", potencia=90)
        quick = Movimiento(nombre="Ataque Rápido", tipo_elemental="Normal", categoria="Físico", potencia=40)
        session.add_all([team, ball, thunder, quick])
        session.flush()
        session.add_all([
            AprendizajeMovimiento(num_pokedex=25, movimiento_id=thunder.id),
            AprendizajeMovimiento(num_pokedex=25, movimiento_id=quick.id),
        ])
        session.commit()
        return {
            "trainer_a": trainer_a.id,
            "trainer_b": trainer_b.id,
            "team": team.id,
            "item": ball.id,
            "thunder": thunder.id,
            "quick": quick.id,
        }


def test_copy_and_paste_preserves_full_pokemon_configuration(session_factory):
    ids = seed_phase7(session_factory)
    trainer = EntrenadorController(session_factory)
    teams = EquipoController(session_factory, portapapeles_service=PortapapelesEquipo())
    pokemon = PokemonController(session_factory)

    source_pokemon = pokemon.anadir_pokemon(ids["team"], 25, 50)
    zero = {key: 0 for key in ("hp", "ataque", "defensa", "ataque_especial", "defensa_especial", "velocidad")}
    pokemon.guardar_configuracion(source_pokemon["id"], {
        "nivel": 50,
        "habilidad": "Estática",
        "naturaleza": "Firme",
        "ivs": {**zero, "ataque": 31},
        "evs": {**zero, "velocidad": 252},
        "objeto_id": ids["item"],
        "movimientos": [
            {"slot": 1, "movimiento_id": ids["thunder"]},
            {"slot": 3, "movimiento_id": ids["quick"]},
        ],
    })

    summary = teams.copiar_equipo(ids["team"])
    assert summary["numero_pokemon"] == 1
    pasted = teams.pegar_equipo("Equipo copiado", ids["trainer_b"])
    assert pasted["numero_pokemon"] == 1

    with session_factory() as session:
        source = session.get(PokemonConfigurado, source_pokemon["id"])
        cloned_team = session.get(Equipo, pasted["id"])
        clone = session.scalar(select(PokemonConfigurado).where(PokemonConfigurado.equipo_id == cloned_team.id))
        assert clone.id != source.id
        assert clone.num_pokedex == source.num_pokedex == 25
        assert clone.nivel == source.nivel == 50
        assert clone.habilidad == "Estática"
        assert clone.naturaleza == "Firme"
        assert clone.objeto_id == ids["item"]
        assert clone.iv_ataque == 31
        assert clone.ev_velocidad == 252
        copied_moves = sorted(clone.movimientos_equipados, key=lambda item: item.slot)
        assert [(item.slot, item.movimiento_id) for item in copied_moves] == [
            (1, ids["thunder"]), (3, ids["quick"])
        ]


def test_paste_requires_a_previous_copy(session_factory):
    ids = seed_phase7(session_factory)
    teams = EquipoController(session_factory)
    with pytest.raises(ValueError, match="Copia primero"):
        teams.pegar_equipo("Equipo nuevo", ids["trainer_b"])


def test_copy_unknown_team_fails(session_factory):
    seed_phase7(session_factory)
    teams = EquipoController(session_factory)
    with pytest.raises(ValueError, match="no existe"):
        teams.copiar_equipo(999)


def test_duplicate_team_creates_new_team_and_new_pokemon_ids(session_factory):
    ids = seed_phase7(session_factory)
    teams = EquipoController(session_factory)
    pokemon = PokemonController(session_factory)
    original = pokemon.anadir_pokemon(ids["team"], 25, 35)

    duplicated = teams.duplicar_equipo(ids["team"])
    assert duplicated["nombre"] == "Equipo Kanto (copia)"
    with session_factory() as session:
        clone = session.scalar(select(PokemonConfigurado).where(PokemonConfigurado.equipo_id == duplicated["id"]))
        assert clone is not None
        assert clone.id != original["id"]
        assert clone.num_pokedex == 25
        assert session.get(Equipo, duplicated["id"]).entrenador_id == ids["trainer_a"]


def test_filter_by_generation_type_and_level(session_factory):
    ids = seed_phase7(session_factory)
    teams = EquipoController(session_factory)
    pokemon = PokemonController(session_factory)
    pokemon.anadir_pokemon(ids["team"], 25, 50)
    pokemon.anadir_pokemon(ids["team"], 1, 25)
    pokemon.anadir_pokemon(ids["team"], 4, 80)

    results = pokemon.filtrar_pokemon_configurados(
        generacion=1, tipo="eléctrico", nivel_minimo=40, nivel_maximo=60,
    )
    assert len(results) == 1
    assert results[0]["nombre"] == "Pikachu"
    assert results[0]["nivel"] == 50
    assert results[0]["equipo"] == "Equipo Kanto"


def test_filter_by_name_and_pokedex_number(session_factory):
    ids = seed_phase7(session_factory)
    pokemon = PokemonController(session_factory)
    pokemon.anadir_pokemon(ids["team"], 25, 20)
    pokemon.anadir_pokemon(ids["team"], 1, 20)

    by_name = pokemon.filtrar_pokemon_configurados(busqueda="bulba")
    by_number = pokemon.filtrar_pokemon_configurados(busqueda="25")
    assert [item["nombre"] for item in by_name] == ["Bulbasaur"]
    assert [item["nombre"] for item in by_number] == ["Pikachu"]


def test_filter_rejects_inverted_level_range(session_factory):
    seed_phase7(session_factory)
    pokemon = PokemonController(session_factory)
    with pytest.raises(ValueError, match="mínimo no puede superar"):
        pokemon.filtrar_pokemon_configurados(nivel_minimo=80, nivel_maximo=20)


def test_compare_species_returns_six_base_stat_differences(session_factory):
    seed_phase7(session_factory)
    pokemon = PokemonController(session_factory)
    result = pokemon.comparar_especies(25, 1)

    assert result["pokemon1"]["nombre"] == "Pikachu"
    assert result["pokemon2"]["nombre"] == "Bulbasaur"
    assert len(result["estadisticas"]) == 6
    hp = next(item for item in result["estadisticas"] if item["clave"] == "hp")
    assert hp["pokemon1"] == 35
    assert hp["pokemon2"] == 45
    assert hp["diferencia"] == -10


def test_compare_rejects_same_or_unknown_species(session_factory):
    seed_phase7(session_factory)
    pokemon = PokemonController(session_factory)
    with pytest.raises(ValueError, match="especies diferentes"):
        pokemon.comparar_especies(25, 25)
    with pytest.raises(ValueError, match="no existe"):
        pokemon.comparar_especies(25, 999)
