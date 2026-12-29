"""Pruebas de roles, mantenimiento de catálogos y registro/estadísticas (Fase 6)."""

import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker

from controllers import CatalogoController, EntrenadorController, EquipoController, EstadisticasController, PokemonController
from database.base import Base
from database.models import (
    AprendizajeMovimiento, EspeciePokemon, Entrenador, Equipo, Movimiento,
    MovimientoEquipado, Objeto, PokemonConfigurado,
)
from services import (
    ContextoSesion, ServicioEstadisticas, ServicioRegistroActividad,
)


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


def seed_catalog(session_factory):
    with session_factory() as session:
        species = EspeciePokemon(
            num_pokedex=25, nombre="Pikachu", tipo1="Eléctrico", habilidad1="Estática",
            hp=35, ataque=55, defensa=40, ataque_especial=50,
            defensa_especial=50, velocidad=90,
        )
        trainer = Entrenador(nombre="Ash")
        session.add_all([species, trainer])
        session.flush()
        team = Equipo(nombre="Kanto", entrenador_id=trainer.id)
        item = Objeto(nombre="Bola Luminosa", categoria="Mejora")
        move = Movimiento(nombre="Rayo", tipo_elemental="Eléctrico", categoria="Especial", potencia=90)
        session.add_all([team, item, move])
        session.flush()
        pokemon = PokemonConfigurado(
            equipo_id=team.id, num_pokedex=25, nivel=50, objeto_id=item.id,
        )
        session.add(pokemon)
        session.flush()
        session.add_all([
            AprendizajeMovimiento(num_pokedex=25, movimiento_id=move.id),
            MovimientoEquipado(pokemon_id=pokemon.id, movimiento_id=move.id, slot=1),
        ])
        session.commit()
        return {
            "trainer_id": trainer.id, "team_id": team.id, "pokemon_id": pokemon.id,
            "object_id": item.id, "move_id": move.id,
        }


def test_catalog_changes_are_restricted_to_admin(session_factory):
    user_context = ContextoSesion("Usuario")
    user_catalog = CatalogoController(session_factory, session_context=user_context)
    with pytest.raises(PermissionError, match="Administrador"):
        user_catalog.crear_objeto("Poción")
    with pytest.raises(PermissionError, match="Administrador"):
        user_catalog.crear_movimiento("Placaje", "Normal")


def test_admin_can_create_and_list_catalog_records(session_factory):
    admin_context = ContextoSesion("Administrador")
    catalog = CatalogoController(session_factory, session_context=admin_context)
    item = catalog.crear_objeto("Poción", "Curación", "Restaura PS", "Recupera PS")
    move = catalog.crear_movimiento("Placaje", "Normal", "Físico", 40, 100, 35, "Ataque físico")
    assert item["nombre"] == "Poción"
    assert move["nombre"] == "Placaje"
    assert catalog.listar_objetos()[0]["nombre"] == "Poción"
    assert catalog.listar_movimientos()[0]["nombre"] == "Placaje"


def test_deleting_object_un_equips_it_and_deleting_move_removes_links(session_factory):
    ids = seed_catalog(session_factory)
    context = ContextoSesion("Administrador")
    catalog = CatalogoController(session_factory, session_context=context)

    assert catalog.eliminar_objeto(ids["object_id"]) == "Bola Luminosa"
    with session_factory() as session:
        pokemon = session.get(PokemonConfigurado, ids["pokemon_id"])
        assert pokemon.objeto_id is None

    assert catalog.eliminar_movimiento(ids["move_id"]) == "Rayo"
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(MovimientoEquipado)) == 0
        assert session.scalar(select(func.count()).select_from(AprendizajeMovimiento)) == 0
        assert session.get(Movimiento, ids["move_id"]) is None


def test_catalog_delete_requires_admin(session_factory):
    ids = seed_catalog(session_factory)
    controller = CatalogoController(session_factory, session_context=ContextoSesion("Usuario"))
    with pytest.raises(PermissionError, match="Administrador"):
        controller.eliminar_objeto(ids["object_id"])
    with pytest.raises(PermissionError, match="Administrador"):
        controller.eliminar_movimiento(ids["move_id"])


def test_activity_service_writes_and_reads_jsonl(tmp_path):
    path = tmp_path / "logs" / "activity.jsonl"
    service = ServicioRegistroActividad(path)
    service.registrar_evento(
        rol="Usuario", accion="PokemonAñadidoAEquipo", tipo_entidad="PokemonConfigurado",
        entidad_id=10, detalles={"num_pokedex": 25, "pokemon_nombre": "Pikachu"},
    )
    records = service.leer_eventos()
    assert len(records) == 1
    assert records[0]["detalles"]["pokemon_nombre"] == "Pikachu"
    assert service.ultimos_eventos(1)[0]["accion"] == "PokemonAñadidoAEquipo"


def test_existing_controllers_log_committed_operations(session_factory, tmp_path):
    ids = seed_catalog(session_factory)
    log = ServicioRegistroActividad(tmp_path / "activity.jsonl")
    context = ContextoSesion("Usuario")
    trainer = EntrenadorController(session_factory, session_context=context, activity_service=log)
    teams = EquipoController(session_factory, session_context=context, activity_service=log)
    pokemon = PokemonController(session_factory, session_context=context, activity_service=log)

    new_trainer = trainer.crear_entrenador("Misty")
    new_team = teams.crear_equipo("Agua", new_trainer["id"])
    new_pokemon = pokemon.anadir_pokemon(new_team["id"], 25, 30)
    pokemon.quitar_pokemon(new_team["id"], new_pokemon["id"])
    teams.eliminar_equipo(new_team["id"])
    trainer.eliminar_entrenador(new_trainer["id"])

    actions = [item["accion"] for item in log.leer_eventos()]
    assert "EntrenadorCreado" in actions
    assert "EquipoCreado" in actions
    assert "PokemonAñadidoAEquipo" in actions
    assert "PokemonRetiradoDeEquipo" in actions
    assert "EquipoEliminado" in actions
    assert "EntrenadorEliminado" in actions


def test_weekly_stats_aggregate_pokemon_objects_and_moves(tmp_path):
    log = ServicioRegistroActividad(tmp_path / "activity.jsonl")
    now = datetime.now(timezone.utc)
    old = now - timedelta(days=12)
    entries = [
        ("PokemonAñadidoAEquipo", "PokemonConfigurado", 1, {"pokemon_nombre": "Pikachu", "num_pokedex": 25}, now - timedelta(days=1)),
        ("PokemonAñadidoAEquipo", "PokemonConfigurado", 2, {"pokemon_nombre": "Pikachu", "num_pokedex": 25}, now - timedelta(days=2)),
        ("ObjetoEquipado", "Objeto", 3, {"objeto_nombre": "Bola Luminosa"}, now - timedelta(days=1)),
        ("MovimientoEquipado", "Movimiento", 4, {"movimiento_nombre": "Rayo"}, now - timedelta(days=1)),
        ("PokemonAñadidoAEquipo", "PokemonConfigurado", 5, {"pokemon_nombre": "Mew", "num_pokedex": 151}, old),
    ]
    for action, entity, entity_id, details, timestamp in entries:
        log.registrar_evento(rol="Usuario", accion=action, tipo_entidad=entity,
                             entidad_id=entity_id, detalles=details, fecha_hora=timestamp)

    report = ServicioEstadisticas(log).generar_informe_semanal(now)
    assert report["total_eventos"] == 4
    assert report["pokemon_mas_usados"] == [{"nombre": "Pikachu", "usos": 2}]
    assert report["objetos_mas_usados"] == [{"nombre": "Bola Luminosa", "usos": 1}]
    assert report["movimientos_mas_usados"] == [{"nombre": "Rayo", "usos": 1}]


def test_weekly_report_is_admin_only(session_factory, tmp_path):
    log = ServicioRegistroActividad(tmp_path / "activity.jsonl")
    stats = ServicioEstadisticas(log)
    user_controller = EstadisticasController(
        session_factory, stats, session_context=ContextoSesion("Usuario"), activity_service=log,
    )
    with pytest.raises(PermissionError, match="Administrador"):
        user_controller.generar_informe_semanal()

    admin_controller = EstadisticasController(
        session_factory, stats, session_context=ContextoSesion("Administrador"), activity_service=log,
    )
    report = admin_controller.generar_informe_semanal()
    assert report["total_eventos"] == 0


def test_species_import_is_admin_only_and_logs_result(session_factory, tmp_path):
    csv_path = tmp_path / "species.csv"
    csv_path.write_text(
        "num_pokedex,nombre,tipo1,hp,ataque,defensa,ataque_especial,defensa_especial,velocidad\n"
        "25,Pikachu,Eléctrico,35,55,40,50,50,90\n",
        encoding="utf-8",
    )
    log = ServicioRegistroActividad(tmp_path / "activity.jsonl")
    user_controller = CatalogoController(
        session_factory, session_context=ContextoSesion("Usuario"), activity_service=log,
    )
    with pytest.raises(PermissionError, match="Administrador"):
        user_controller.importar_especies(str(csv_path))

    admin_controller = CatalogoController(
        session_factory, session_context=ContextoSesion("Administrador"), activity_service=log,
    )
    result = admin_controller.importar_especies(str(csv_path))
    assert result == {"creadas": 1, "actualizadas": 0, "total": 1}
    assert log.leer_eventos()[0]["accion"] == "CatalogoEspeciesImportado"


def test_configuring_pokemon_logs_object_and_move_usage(session_factory, tmp_path):
    from services.validador_configuracion import STAT_KEYS

    ids = seed_catalog(session_factory)
    log = ServicioRegistroActividad(tmp_path / "activity.jsonl")
    controller = PokemonController(
        session_factory,
        session_context=ContextoSesion("Usuario"),
        activity_service=log,
    )
    with session_factory() as session:
        move = session.scalar(select(Movimiento).where(Movimiento.nombre == "Rayo"))
        item = session.scalar(select(Objeto).where(Objeto.nombre == "Bola Luminosa"))
        # La semilla ya ha equipado ambos registros, por lo que primero se deja el Pokémon vacío.
        pokemon = session.get(PokemonConfigurado, ids["pokemon_id"])
        pokemon.objeto_id = None
        session.query(MovimientoEquipado).filter_by(pokemon_id=pokemon.id).delete()
        session.commit()
        move_id, item_id = move.id, item.id

    zero_stats = {key: 0 for key in STAT_KEYS}
    controller.guardar_configuracion(ids["pokemon_id"], {
        "nivel": 50,
        "habilidad": "Estática",
        "naturaleza": None,
        "ivs": zero_stats,
        "evs": zero_stats,
        "objeto_id": item_id,
        "movimientos": [{"slot": 1, "movimiento_id": move_id}],
    })
    actions = [entry["accion"] for entry in log.leer_eventos()]
    assert "PokemonConfiguracionActualizada" in actions
    assert "ObjetoEquipado" in actions
    assert "MovimientoEquipado" in actions
