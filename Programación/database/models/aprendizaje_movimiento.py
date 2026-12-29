"""Tabla de compatibilidad entre números de Pokédex y movimientos aprendibles."""

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class AprendizajeMovimiento(Base):
    __tablename__ = "aprendizajes_movimiento"

    num_pokedex: Mapped[int] = mapped_column(
        ForeignKey("especies_pokemon.num_pokedex", ondelete="CASCADE"), primary_key=True
    )
    movimiento_id: Mapped[int] = mapped_column(
        ForeignKey("movimientos.id", ondelete="CASCADE"), primary_key=True
    )

    especie: Mapped["EspeciePokemon"] = relationship(back_populates="movimientos_aprendibles")
    movimiento: Mapped["Movimiento"] = relationship(back_populates="especies_compatibles")
