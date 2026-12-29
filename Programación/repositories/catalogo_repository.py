"""Persistencia de los catálogos de objetos y movimientos."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import AprendizajeMovimiento, Movimiento, MovimientoEquipado, Objeto, PokemonConfigurado


class CatalogoRepository:
    def listar_objetos(self, session: Session) -> list[Objeto]:
        return list(session.scalars(select(Objeto).order_by(Objeto.nombre.asc())).all())

    def listar_movimientos(self, session: Session) -> list[Movimiento]:
        return list(session.scalars(select(Movimiento).order_by(Movimiento.nombre.asc())).all())

    def buscar_objeto(self, session: Session, objeto_id: int) -> Objeto | None:
        return session.get(Objeto, objeto_id)

    def buscar_movimiento(self, session: Session, movimiento_id: int) -> Movimiento | None:
        return session.get(Movimiento, movimiento_id)

    def buscar_objeto_nombre(self, session: Session, nombre: str) -> Objeto | None:
        return session.scalar(select(Objeto).where(Objeto.nombre == nombre))

    def buscar_movimiento_nombre(self, session: Session, nombre: str) -> Movimiento | None:
        return session.scalar(select(Movimiento).where(Movimiento.nombre == nombre))

    def crear_objeto(self, session: Session, **values) -> Objeto:
        item = Objeto(**values)
        session.add(item)
        session.flush()
        return item

    def crear_movimiento(self, session: Session, **values) -> Movimiento:
        move = Movimiento(**values)
        session.add(move)
        session.flush()
        return move

    def eliminar_objeto(self, session: Session, item: Objeto) -> None:
        # La especificación indica que los Pokémon que lo llevan deben quedar sin objeto.
        session.query(PokemonConfigurado).filter(
            PokemonConfigurado.objeto_id == item.id
        ).update({PokemonConfigurado.objeto_id: None}, synchronize_session=False)
        session.flush()
        session.delete(item)

    def eliminar_movimiento(self, session: Session, move: Movimiento) -> None:
        # Retirar primero sus usos y compatibilidades hace explícito el efecto colateral.
        session.query(MovimientoEquipado).filter(
            MovimientoEquipado.movimiento_id == move.id
        ).delete(synchronize_session=False)
        session.query(AprendizajeMovimiento).filter(
            AprendizajeMovimiento.movimiento_id == move.id
        ).delete(synchronize_session=False)
        session.flush()
        session.delete(move)
