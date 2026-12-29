"""Asociación entre Pokémon configurado y movimiento, conservando el slot 1..4."""

from sqlalchemy import CheckConstraint, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class MovimientoEquipado(Base):
    __tablename__ = "movimientos_equipados"
    __table_args__ = (
        CheckConstraint("slot BETWEEN 1 AND 4", name="ck_movimiento_equipado_slot_1_4"),
        UniqueConstraint("pokemon_id", "slot", name="uq_pokemon_slot_movimiento"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    pokemon_id: Mapped[int] = mapped_column(
        ForeignKey("pokemon_configurados.id", ondelete="CASCADE"), nullable=False, index=True
    )
    movimiento_id: Mapped[int] = mapped_column(
        ForeignKey("movimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    slot: Mapped[int] = mapped_column(Integer, nullable=False)

    pokemon: Mapped["PokemonConfigurado"] = relationship(back_populates="movimientos_equipados")
    movimiento: Mapped["Movimiento"] = relationship(back_populates="equipamientos")

    def __repr__(self) -> str:
        return f"MovimientoEquipado(pokemon_id={self.pokemon_id}, slot={self.slot}, movimiento_id={self.movimiento_id})"
