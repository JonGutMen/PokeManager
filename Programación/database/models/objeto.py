"""Modelo del catálogo de objetos equipables."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Objeto(Base):
    __tablename__ = "objetos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    descripcion: Mapped[str | None] = mapped_column(String(500), nullable=True)
    efecto: Mapped[str | None] = mapped_column(String(500), nullable=True)
    categoria: Mapped[str | None] = mapped_column(String(60), nullable=True)

    pokemon_configurados: Mapped[list["PokemonConfigurado"]] = relationship(
        back_populates="objeto",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"Objeto(id={self.id}, nombre={self.nombre!r})"
