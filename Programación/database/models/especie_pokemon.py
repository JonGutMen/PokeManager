"""Modelo de especie de la Pokédex.

El número nacional de la Pokédex identifica directamente la especie y es su
clave primaria. Los ejemplares configurados mantienen su propio ID.
"""

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class EspeciePokemon(Base):
    __tablename__ = "especies_pokemon"
    __table_args__ = (
        CheckConstraint("num_pokedex > 0", name="ck_especie_num_pokedex_positivo"),
        CheckConstraint("generacion IS NULL OR generacion > 0", name="ck_especie_generacion_positiva"),
        CheckConstraint(
            "hp >= 0 AND ataque >= 0 AND defensa >= 0 AND "
            "ataque_especial >= 0 AND defensa_especial >= 0 AND velocidad >= 0",
            name="ck_especie_estadisticas_no_negativas",
        ),
    )

    # La Pokédex es la identidad estable de una especie: no se genera otro ID.
    num_pokedex: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    especie: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tipo1: Mapped[str] = mapped_column(String(30), nullable=False)
    tipo2: Mapped[str | None] = mapped_column(String(30), nullable=True)
    habilidad1: Mapped[str | None] = mapped_column(String(100), nullable=True)
    habilidad2: Mapped[str | None] = mapped_column(String(100), nullable=True)
    habilidad_oculta: Mapped[str | None] = mapped_column(String(100), nullable=True)
    generacion: Mapped[int | None] = mapped_column(Integer, nullable=True)

    hp: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ataque: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    defensa: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ataque_especial: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    defensa_especial: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    velocidad: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    configuraciones: Mapped[list["PokemonConfigurado"]] = relationship(
        back_populates="especie",
        passive_deletes=True,
    )
    movimientos_aprendibles: Mapped[list["AprendizajeMovimiento"]] = relationship(
        back_populates="especie",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @property
    def estadisticas_base(self) -> dict[str, int]:
        return {
            "hp": self.hp,
            "ataque": self.ataque,
            "defensa": self.defensa,
            "ataque_especial": self.ataque_especial,
            "defensa_especial": self.defensa_especial,
            "velocidad": self.velocidad,
        }

    def __repr__(self) -> str:
        return f"EspeciePokemon(num_pokedex={self.num_pokedex}, nombre={self.nombre!r})"
