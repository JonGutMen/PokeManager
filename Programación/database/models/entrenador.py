"""Modelo de entrenador."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Entrenador(Base):
    __tablename__ = "entrenadores"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, index=True)

    equipos: Mapped[list["Equipo"]] = relationship(
        back_populates="entrenador",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"Entrenador(id={self.id}, nombre={self.nombre!r})"
