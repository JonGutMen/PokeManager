"""Modelo de equipo."""

from sqlalchemy import ForeignKey, String, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Equipo(Base):
    __tablename__ = "equipos"
    __table_args__ = (Index("ix_equipos_entrenador_nombre", "entrenador_id", "nombre"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80), nullable=False)
    entrenador_id: Mapped[int] = mapped_column(
        ForeignKey("entrenadores.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    entrenador: Mapped["Entrenador"] = relationship(back_populates="equipos")
    pokemon: Mapped[list["PokemonConfigurado"]] = relationship(
        back_populates="equipo",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PokemonConfigurado.id",
    )

    def __repr__(self) -> str:
        return f"Equipo(id={self.id}, nombre={self.nombre!r}, entrenador_id={self.entrenador_id})"
