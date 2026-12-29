"""Modelo del catálogo general de movimientos."""

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Movimiento(Base):
    __tablename__ = "movimientos"
    __table_args__ = (
        CheckConstraint("potencia IS NULL OR potencia >= 0", name="ck_movimiento_potencia_no_negativa"),
        CheckConstraint("precision IS NULL OR (precision >= 0 AND precision <= 100)", name="ck_movimiento_precision_valida"),
        CheckConstraint("pp IS NULL OR pp >= 0", name="ck_movimiento_pp_no_negativo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    id_externo: Mapped[int | None] = mapped_column(Integer, nullable=True, unique=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    tipo_elemental: Mapped[str] = mapped_column(String(30), nullable=False)
    categoria: Mapped[str | None] = mapped_column(String(40), nullable=True)
    potencia: Mapped[int | None] = mapped_column(Integer, nullable=True)
    precision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    descripcion: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    equipamientos: Mapped[list["MovimientoEquipado"]] = relationship(
        back_populates="movimiento",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    especies_compatibles: Mapped[list["AprendizajeMovimiento"]] = relationship(
        back_populates="movimiento",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"Movimiento(id={self.id}, nombre={self.nombre!r})"
