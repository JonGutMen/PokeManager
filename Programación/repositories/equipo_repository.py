"""Consultas y operaciones de persistencia para equipos."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from database.models import (
    AprendizajeMovimiento,
    Equipo,
    EspeciePokemon,
    Movimiento,
    MovimientoEquipado,
    Objeto,
    PokemonConfigurado,
)

STAT_KEYS = ("hp", "ataque", "defensa", "ataque_especial", "defensa_especial", "velocidad")


class EquipoRepository:
    """Oculta las consultas SQLAlchemy relacionadas con Equipo."""

    def listar(self, session: Session) -> list[Equipo]:
        statement = (
            select(Equipo)
            .options(joinedload(Equipo.entrenador), selectinload(Equipo.pokemon))
            .order_by(Equipo.nombre.asc(), Equipo.id.asc())
        )
        return list(session.scalars(statement).unique().all())

    def buscar_por_id(self, session: Session, equipo_id: int) -> Equipo | None:
        statement = (
            select(Equipo)
            .where(Equipo.id == equipo_id)
            .options(joinedload(Equipo.entrenador), selectinload(Equipo.pokemon))
        )
        return session.scalars(statement).unique().first()

    def contar_pokemon(self, session: Session, equipo_id: int) -> int:
        statement = select(func.count()).select_from(PokemonConfigurado).where(
            PokemonConfigurado.equipo_id == equipo_id
        )
        return int(session.scalar(statement) or 0)

    def crear(self, session: Session, nombre: str, entrenador_id: int) -> Equipo:
        equipo = Equipo(nombre=nombre, entrenador_id=entrenador_id)
        session.add(equipo)
        session.flush()
        return equipo

    def eliminar(self, session: Session, equipo: Equipo) -> None:
        session.delete(equipo)

    def crear_snapshot(self, session: Session, equipo_id: int) -> dict:
        """Extrae un equipo y toda su configuración en datos simples, sin objetos ORM."""
        statement = (
            select(Equipo)
            .where(Equipo.id == equipo_id)
            .options(
                joinedload(Equipo.entrenador),
                selectinload(Equipo.pokemon).selectinload(PokemonConfigurado.movimientos_equipados),
            )
        )
        team = session.scalars(statement).unique().first()
        if team is None:
            raise ValueError("El equipo que quieres copiar ya no existe.")

        pokemon_snapshot = []
        for pokemon in team.pokemon:
            entry = {
                "num_pokedex": pokemon.num_pokedex,
                "nivel": pokemon.nivel,
                "habilidad": pokemon.habilidad,
                "naturaleza": pokemon.naturaleza,
                "objeto_id": pokemon.objeto_id,
                "ivs": {key: getattr(pokemon, f"iv_{key}") for key in STAT_KEYS},
                "evs": {key: getattr(pokemon, f"ev_{key}") for key in STAT_KEYS},
                "movimientos": [
                    {"slot": move.slot, "movimiento_id": move.movimiento_id}
                    for move in sorted(pokemon.movimientos_equipados, key=lambda item: item.slot)
                ],
            }
            pokemon_snapshot.append(entry)

        return {
            "equipo_id": team.id,
            "nombre": team.nombre,
            "entrenador_id": team.entrenador_id,
            "entrenador": team.entrenador.nombre,
            "pokemon": pokemon_snapshot,
        }

    def crear_desde_snapshot(
        self,
        session: Session,
        snapshot: dict,
        nombre: str,
        entrenador_id: int,
    ) -> Equipo:
        """Crea un equipo y genera nuevos IDs para sus ejemplares y slots de movimientos."""
        pokemon_entries = snapshot.get("pokemon", [])
        if len(pokemon_entries) > 6:
            raise ValueError("La copia contiene más de seis Pokémon y no se puede pegar.")

        team = self.crear(session, nombre, entrenador_id)
        for entry in pokemon_entries:
            num_pokedex = int(entry["num_pokedex"])
            if session.get(EspeciePokemon, num_pokedex) is None:
                raise ValueError(f"La especie N.º {num_pokedex} ya no existe en la Pokédex.")

            object_id = entry.get("objeto_id")
            if object_id is not None and session.get(Objeto, object_id) is None:
                raise ValueError("Uno de los objetos de la copia ya no existe en el catálogo.")

            ivs = entry.get("ivs", {})
            evs = entry.get("evs", {})
            pokemon = PokemonConfigurado(
                equipo_id=team.id,
                num_pokedex=num_pokedex,
                nivel=int(entry.get("nivel", 1)),
                habilidad=entry.get("habilidad"),
                naturaleza=entry.get("naturaleza"),
                objeto_id=object_id,
                **{f"iv_{key}": int(ivs.get(key, 0)) for key in STAT_KEYS},
                **{f"ev_{key}": int(evs.get(key, 0)) for key in STAT_KEYS},
            )
            session.add(pokemon)
            session.flush()

            seen_slots: set[int] = set()
            seen_moves: set[int] = set()
            for move_entry in entry.get("movimientos", []):
                slot = int(move_entry["slot"])
                move_id = int(move_entry["movimiento_id"])
                if slot not in (1, 2, 3, 4) or slot in seen_slots:
                    raise ValueError("La copia contiene posiciones de movimientos no válidas o repetidas.")
                if move_id in seen_moves:
                    raise ValueError("La copia contiene un movimiento duplicado.")
                if session.get(Movimiento, move_id) is None:
                    raise ValueError("Uno de los movimientos de la copia ya no existe en el catálogo.")
                compatible = session.scalar(
                    select(AprendizajeMovimiento).where(
                        AprendizajeMovimiento.num_pokedex == num_pokedex,
                        AprendizajeMovimiento.movimiento_id == move_id,
                    )
                )
                if compatible is None:
                    raise ValueError(
                        f"El movimiento {move_id} ya no figura como compatible con la especie N.º {num_pokedex}."
                    )
                seen_slots.add(slot)
                seen_moves.add(move_id)
                session.add(MovimientoEquipado(
                    pokemon_id=pokemon.id,
                    movimiento_id=move_id,
                    slot=slot,
                ))

        session.flush()
        return team
