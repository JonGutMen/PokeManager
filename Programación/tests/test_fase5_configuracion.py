"""Pruebas de configuración, validación y cálculo de la Fase 5."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from controllers import EntrenadorController, EquipoController, PokemonController
from database.base import Base
from database.models import (
    AprendizajeMovimiento,
    EspeciePokemon,
    Movimiento,
    Objeto,
    PokemonConfigurado,
)
from services import CalculadoraEstadisticas, ReglasJuego, ValidadorConfiguracion
from services.validador_configuracion import NATURALEZAS


@pytest.fixture()
def session_factory():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    yield factory
    engine.dispose()


def seed_phase5(session_factory):
    with session_factory() as session:
        species = EspeciePokemon(
            num_pokedex=25,
            nombre="Pikachu",
            tipo1="Eléctrico",
            habilidad1="Estática",
            habilidad2="Pararrayos",
            habilidad_oculta="Electricidad Estática",
            hp=35,
            ataque=55,
            defensa=40,
            ataque_especial=50,
            defensa_especial=50,
            velocidad=90,
        )
        tackle = Movimiento(nombre="Placaje", tipo_elemental="Normal", categoria="Físico", potencia=40)
        thunderbolt = Movimiento(nombre="Rayo", tipo_elemental="Eléctrico", categoria="Especial", potencia=90)
        ember = Movimiento(nombre="Ascuas", tipo_elemental="Fuego", categoria="Especial", potencia=40)
        item = Objeto(nombre="Bola Luminosa", categoria="Mejora")
        session.add_all([species, tackle, thunderbolt, ember, item])
        session.flush()
        session.add_all([
            AprendizajeMovimiento(num_pokedex=species.num_pokedex, movimiento_id=tackle.id),
            AprendizajeMovimiento(num_pokedex=species.num_pokedex, movimiento_id=thunderbolt.id),
        ])
        session.commit()


def create_pokemon(session_factory):
    seed_phase5(session_factory)
    trainer = EntrenadorController(session_factory).crear_entrenador("Ash")
    team = EquipoController(session_factory).crear_equipo("Equipo Kanto", trainer["id"])
    pokemon = PokemonController(session_factory).anadir_pokemon(team["id"], 25, nivel=50)
    return pokemon["id"]


def blank_vectors():
    keys = ("hp", "ataque", "defensa", "ataque_especial", "defensa_especial", "velocidad")
    return {key: 0 for key in keys}


def test_calculator_uses_modern_formula_and_nature():
    calculator = CalculadoraEstadisticas()
    base = {key: 50 for key in blank_vectors()}
    ivs = {key: 31 for key in blank_vectors()}
    evs = {key: 252 for key in blank_vectors()}
    # La política EV se valida aparte; la calculadora recibe valores ya validados.
    result = calculator.calcular(base, ivs, evs, 50, "Firme")
    assert result["hp"] == 157
    assert result["ataque"] == 112
    assert result["ataque_especial"] == 91


def test_all_25_natures_are_available():
    assert len(NATURALEZAS) == 25
    assert "Firme" in NATURALEZAS
    assert "Miedosa" in NATURALEZAS


def test_validator_rejects_iv_outside_range():
    validator = ValidadorConfiguracion()
    values = blank_vectors()
    values["hp"] = 32
    with pytest.raises(ValueError, match="IV de hp"):
        validator.validar_ivs(values)


def test_validator_rejects_ev_per_stat_and_total_limits():
    validator = ValidadorConfiguracion()
    evs = blank_vectors()
    evs["ataque"] = 253
    with pytest.raises(ValueError, match="EV de ataque"):
        validator.validar_evs(evs)

    evs = blank_vectors()
    evs.update({"hp": 252, "ataque": 252, "velocidad": 12})
    with pytest.raises(ValueError, match="máximo configurado es 510"):
        validator.validar_evs(evs)


def test_validator_rejects_invalid_level_and_nature():
    validator = ValidadorConfiguracion()
    with pytest.raises(ValueError, match="nivel debe estar entre"):
        validator.validar_nivel(101)
    with pytest.raises(ValueError, match="naturaleza válida"):
        validator.validar_naturaleza("NaturalezaInventada")


def test_controller_saves_full_configuration_and_calculates_stats(session_factory):
    pokemon_id = create_pokemon(session_factory)
    controller = PokemonController(session_factory)
    objects = controller.listar_objetos()
    compatible = controller.listar_movimientos_compatibles(pokemon_id)
    assert {move["nombre"] for move in compatible} == {"Placaje", "Rayo"}
    item = next(item for item in objects if item["nombre"] == "Bola Luminosa")
    tackle = next(move for move in compatible if move["nombre"] == "Placaje")
    thunderbolt = next(move for move in compatible if move["nombre"] == "Rayo")

    ivs = blank_vectors()
    evs = blank_vectors()
    ivs["ataque"] = 31
    evs["ataque"] = 252
    saved = controller.guardar_configuracion(pokemon_id, {
        "nivel": 50,
        "habilidad": "Estática",
        "naturaleza": "Firme",
        "ivs": ivs,
        "evs": evs,
        "objeto_id": item["id"],
        "movimientos": [
            {"slot": 1, "movimiento_id": tackle["id"]},
            {"slot": 2, "movimiento_id": thunderbolt["id"]},
        ],
    })

    assert saved["nivel"] == 50
    assert saved["habilidad"] == "Estática"
    assert saved["naturaleza"] == "Firme"
    assert saved["objeto_nombre"] == "Bola Luminosa"
    assert len(saved["movimientos"]) == 2
    assert saved["estadisticas_finales"]["ataque"] > saved["estadisticas_base"]["ataque"]


def test_controller_rejects_ability_not_registered_for_species(session_factory):
    pokemon_id = create_pokemon(session_factory)
    controller = PokemonController(session_factory)
    with pytest.raises(ValueError, match="no pertenece a las habilidades registradas"):
        controller.guardar_configuracion(pokemon_id, {
            "nivel": 10,
            "habilidad": "Habilidad inventada",
            "naturaleza": None,
            "ivs": blank_vectors(),
            "evs": blank_vectors(),
            "objeto_id": None,
            "movimientos": [],
        })


def test_controller_rejects_move_not_compatible_with_species(session_factory):
    pokemon_id = create_pokemon(session_factory)
    controller = PokemonController(session_factory)
    with session_factory() as session:
        ember = session.scalar(select(Movimiento).where(Movimiento.nombre == "Ascuas"))
        ember_id = ember.id
    with pytest.raises(ValueError, match="no es compatible"):
        controller.guardar_configuracion(pokemon_id, {
            "nivel": 10,
            "habilidad": "",
            "naturaleza": None,
            "ivs": blank_vectors(),
            "evs": blank_vectors(),
            "objeto_id": None,
            "movimientos": [{"slot": 1, "movimiento_id": ember_id}],
        })


def test_controller_rejects_ev_total_over_configured_limit(session_factory):
    pokemon_id = create_pokemon(session_factory)
    controller = PokemonController(session_factory)
    evs = blank_vectors()
    evs.update({"hp": 252, "ataque": 252, "velocidad": 7})
    with pytest.raises(ValueError, match="máximo configurado es 510"):
        controller.guardar_configuracion(pokemon_id, {
            "nivel": 10, "habilidad": "", "naturaleza": None,
            "ivs": blank_vectors(), "evs": evs, "objeto_id": None, "movimientos": [],
        })


def test_controller_rejects_more_than_four_moves_and_duplicate_slots(session_factory):
    pokemon_id = create_pokemon(session_factory)
    controller = PokemonController(session_factory)
    move_id = controller.listar_movimientos_compatibles(pokemon_id)[0]["id"]
    base = {
        "nivel": 10, "habilidad": "", "naturaleza": None,
        "ivs": blank_vectors(), "evs": blank_vectors(), "objeto_id": None,
    }
    with pytest.raises(ValueError, match="más de cuatro"):
        controller.guardar_configuracion(pokemon_id, {
            **base,
            "movimientos": [{"slot": i, "movimiento_id": move_id} for i in range(1, 6)],
        })
    with pytest.raises(ValueError, match="está repetida"):
        controller.guardar_configuracion(pokemon_id, {
            **base,
            "movimientos": [
                {"slot": 1, "movimiento_id": move_id},
                {"slot": 1, "movimiento_id": move_id},
            ],
        })


def test_controller_can_remove_item_and_moves(session_factory):
    pokemon_id = create_pokemon(session_factory)
    controller = PokemonController(session_factory)
    item = controller.listar_objetos()[0]
    move = controller.listar_movimientos_compatibles(pokemon_id)[0]
    base = {
        "nivel": 10, "habilidad": "", "naturaleza": None,
        "ivs": blank_vectors(), "evs": blank_vectors(),
    }
    controller.guardar_configuracion(pokemon_id, {
        **base, "objeto_id": item["id"],
        "movimientos": [{"slot": 1, "movimiento_id": move["id"]}],
    })
    updated = controller.guardar_configuracion(pokemon_id, {
        **base, "objeto_id": None, "movimientos": [],
    })
    assert updated["objeto_id"] is None
    assert updated["movimientos"] == []


def test_rules_can_be_customized_without_changing_controller_code(tmp_path):
    config = tmp_path / "rules.json"
    config.write_text(
        '{"perfil_formula":"gen3_plus","nivel_minimo":1,"nivel_maximo":100,'
        '"iv_minimo":0,"iv_maximo":31,"ev_maximo_total":400,'
        '"ev_maximo_estadistica":200}',
        encoding="utf-8",
    )
    from services import cargar_reglas
    rules = cargar_reglas(config)
    validator = ValidadorConfiguracion(rules)
    evs = blank_vectors()
    evs["ataque"] = 201
    with pytest.raises(ValueError, match="EV de ataque"):
        validator.validar_evs(evs)


def test_controller_can_replace_a_move_in_an_occupied_slot(session_factory):
    pokemon_id = create_pokemon(session_factory)
    controller = PokemonController(session_factory)
    moves = controller.listar_movimientos_compatibles(pokemon_id)
    base = {
        "nivel": 20, "habilidad": "", "naturaleza": None,
        "ivs": blank_vectors(), "evs": blank_vectors(), "objeto_id": None,
    }
    first = next(move for move in moves if move["nombre"] == "Placaje")
    second = next(move for move in moves if move["nombre"] == "Rayo")
    controller.guardar_configuracion(pokemon_id, {
        **base, "movimientos": [{"slot": 1, "movimiento_id": first["id"]}],
    })
    updated = controller.guardar_configuracion(pokemon_id, {
        **base, "movimientos": [{"slot": 1, "movimiento_id": second["id"]}],
    })
    assert updated["movimientos"] == [
        {"slot": 1, "movimiento_id": second["id"], "nombre": "Rayo"}
    ]
