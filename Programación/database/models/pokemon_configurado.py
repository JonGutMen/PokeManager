"""Modelo de un ejemplar de Pokémon configurado dentro de un equipo."""

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


_IV_COLUMNS = ("iv_hp", "iv_ataque", "iv_defensa", "iv_ataque_especial", "iv_defensa_especial", "iv_velocidad")
_EV_COLUMNS = ("ev_hp", "ev_ataque", "ev_defensa", "ev_ataque_especial", "ev_defensa_especial", "ev_velocidad")
_iv_checks = " AND ".join(f"{column} BETWEEN 0 AND 31" for column in _IV_COLUMNS)
_ev_checks = " AND ".join(f"{column} >= 0" for column in _EV_COLUMNS)


class PokemonConfigurado(Base):
    __tablename__ = "pokemon_configurados"
    __table_args__ = (
        CheckConstraint("nivel >= 1", name="ck_pokemon_nivel_positivo"),
        CheckConstraint(_iv_checks, name="ck_pokemon_iv_0_31"),
        CheckConstraint(_ev_checks, name="ck_pokemon_ev_no_negativos"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    equipo_id: Mapped[int] = mapped_column(
        ForeignKey("equipos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    num_pokedex: Mapped[int] = mapped_column(
        ForeignKey("especies_pokemon.num_pokedex", ondelete="RESTRICT"), nullable=False, index=True
    )
    nivel: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    habilidad: Mapped[str | None] = mapped_column(String(100), nullable=True)
    naturaleza: Mapped[str | None] = mapped_column(String(40), nullable=True)
    objeto_id: Mapped[int | None] = mapped_column(
        ForeignKey("objetos.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # IV individuales: restricciones 0..31 según los requisitos.
    iv_hp: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    iv_ataque: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    iv_defensa: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    iv_ataque_especial: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    iv_defensa_especial: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    iv_velocidad: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # EV individuales: no se fija el máximo total porque el documento lo deja pendiente.
    ev_hp: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ev_ataque: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ev_defensa: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ev_ataque_especial: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ev_defensa_especial: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ev_velocidad: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    equipo: Mapped["Equipo"] = relationship(back_populates="pokemon")
    especie: Mapped["EspeciePokemon"] = relationship(back_populates="configuraciones")
    objeto: Mapped["Objeto | None"] = relationship(back_populates="pokemon_configurados")
    movimientos_equipados: Mapped[list["MovimientoEquipado"]] = relationship(
        back_populates="pokemon",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="MovimientoEquipado.slot",
    )

    def __repr__(self) -> str:
        return f"PokemonConfigurado(id={self.id}, num_pokedex={self.num_pokedex}, equipo_id={self.equipo_id})"
