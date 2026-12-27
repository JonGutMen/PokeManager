"""Tabla de compatibilidad entre especies y movimientos que pueden aprender."""

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class AprendizajeMovimiento(Base):
    __tablename__ = "aprendizajes_movimiento"

    especie_id: Mapped[int] = mapped_column(
        ForeignKey("especies_pokemon.id", ondelete="CASCADE"), primary_key=True
    )
    movimiento_id: Mapped[int] = mapped_column(
        ForeignKey("movimientos.id", ondelete="CASCADE"), primary_key=True
    )

    especie: Mapped["EspeciePokemon"] = relationship(back_populates="movimientos_aprendibles")
    movimiento: Mapped["Movimiento"] = relationship(back_populates="especies_compatibles")
