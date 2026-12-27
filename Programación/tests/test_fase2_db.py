"""Pruebas básicas del esquema de la fase 2."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy import event

from database.base import Base
from database.models import (
    AprendizajeMovimiento,
    Entrenador,
    Equipo,
    EspeciePokemon,
    Movimiento,
    MovimientoEquipado,
    Objeto,
    PokemonConfigurado,
)


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:", future=True)

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    with Session() as db:
        yield db
    engine.dispose()


def test_create_trainer_team_and_pokemon(session):
    trainer = Entrenador(nombre="Ash")
    species = EspeciePokemon(
        num_pokedex=25,
        nombre="Pikachu",
        tipo1="Eléctrico",
        hp=35,
        ataque=55,
        defensa=40,
        ataque_especial=50,
        defensa_especial=50,
        velocidad=90,
    )
    team = Equipo(nombre="Equipo principal", entrenador=trainer)
    configured = PokemonConfigurado(equipo=team, especie=species, nivel=50)
    session.add_all([trainer, species])
    session.commit()

    loaded = session.scalar(select(Entrenador).where(Entrenador.nombre == "Ash"))
    assert loaded is not None
    assert loaded.equipos[0].pokemon[0].especie.nombre == "Pikachu"


def test_one_object_can_be_equipped_and_removed_from_catalog(session):
    trainer = Entrenador(nombre="Misty")
    team = Equipo(nombre="Agua", entrenador=trainer)
    species = EspeciePokemon(
        num_pokedex=7, nombre="Squirtle", tipo1="Agua",
        hp=44, ataque=48, defensa=65, ataque_especial=50,
        defensa_especial=64, velocidad=43,
    )
    item = Objeto(nombre="Restos")
    configured = PokemonConfigurado(equipo=team, especie=species, objeto=item, nivel=20)
    session.add_all([trainer, species, item])
    session.commit()

    session.delete(item)
    session.commit()
    session.refresh(configured)
    assert configured.objeto_id is None


def test_iv_constraint_rejects_values_outside_zero_to_31(session):
    trainer = Entrenador(nombre="Brock")
    team = Equipo(nombre="Roca", entrenador=trainer)
    species = EspeciePokemon(
        num_pokedex=95, nombre="Onix", tipo1="Roca", tipo2="Tierra",
        hp=35, ataque=45, defensa=160, ataque_especial=30,
        defensa_especial=45, velocidad=70,
    )
    session.add_all([trainer, species])
    session.flush()
    bad = PokemonConfigurado(equipo=team, especie=species, nivel=10, iv_hp=32)
    session.add(bad)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_move_slot_is_limited_and_unique(session):
    trainer = Entrenador(nombre="Gary")
    team = Equipo(nombre="Competitivo", entrenador=trainer)
    species = EspeciePokemon(
        num_pokedex=6, nombre="Charizard", tipo1="Fuego", tipo2="Volador",
        hp=78, ataque=84, defensa=78, ataque_especial=109,
        defensa_especial=85, velocidad=100,
    )
    move1 = Movimiento(nombre="Lanzallamas", tipo_elemental="Fuego")
    move2 = Movimiento(nombre="Vuelo", tipo_elemental="Volador")
    configured = PokemonConfigurado(equipo=team, especie=species, nivel=50)
    session.add_all([trainer, species, move1, move2])
    session.flush()
    configured.movimientos_equipados.extend([
        MovimientoEquipado(movimiento=move1, slot=1),
        MovimientoEquipado(movimiento=move2, slot=2),
    ])
    session.commit()
    assert len(configured.movimientos_equipados) == 2

    session.add(MovimientoEquipado(pokemon=configured, movimiento=move1, slot=1))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_learning_relation_links_species_and_move(session):
    species = EspeciePokemon(
        num_pokedex=1, nombre="Bulbasaur", tipo1="Planta", tipo2="Veneno",
        hp=45, ataque=49, defensa=49, ataque_especial=65,
        defensa_especial=65, velocidad=45,
    )
    move = Movimiento(nombre="Placaje", tipo_elemental="Normal")
    session.add_all([species, move])
    session.flush()
    session.add(AprendizajeMovimiento(especie=species, movimiento=move))
    session.commit()
    assert len(species.movimientos_aprendibles) == 1


def test_species_csv_import_creates_and_updates_records(session, tmp_path):
    from database.import_catalog import import_species

    csv_file = tmp_path / "especies.csv"
    csv_file.write_text(
        "num_pokedex,nombre,especie,tipo1,tipo2,generacion,hp,ataque,defensa,ataque_especial,defensa_especial,velocidad\n"
        "1,Bulbasaur,Semilla,Planta,Veneno,1,45,49,49,65,65,45\n",
        encoding="utf-8",
    )

    assert import_species(session, csv_file) == (1, 0)
    session.commit()
    assert import_species(session, csv_file) == (0, 1)
    session.commit()
    assert session.scalar(select(EspeciePokemon).where(EspeciePokemon.num_pokedex == 1)).nombre == "Bulbasaur"
