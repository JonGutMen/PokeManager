"""Diálogos para seleccionar y configurar Pokémon de un equipo (Fase 5)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from services import CalculadoraEstadisticas
from ui.dialogs import add_accept_cancel_buttons
from services.validador_configuracion import NATURALEZAS, STAT_KEYS

STAT_LABELS = {
    "hp": "PS",
    "ataque": "Ataque",
    "defensa": "Defensa",
    "ataque_especial": "Ataque especial",
    "defensa_especial": "Defensa especial",
    "velocidad": "Velocidad",
}


class SelectPokemonDialog(QDialog):
    """Permite elegir un Pokémon ya incorporado al equipo para editarlo."""

    def __init__(self, pokemon_list: list[dict], parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Seleccionar Pokémon")
        self.setMinimumWidth(440)
        self.pokemon_combo = QComboBox(self)
        for pokemon in pokemon_list:
            self.pokemon_combo.addItem(
                f"N.º {pokemon['num_pokedex']:03d} · {pokemon['nombre']} · Nivel {pokemon['nivel']} (ID: {pokemon['id']})",
                pokemon["id"],
            )
        root = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Pokémon del equipo", self.pokemon_combo)
        root.addLayout(form)
        add_accept_cancel_buttons(self, root, self.accept)

    def pokemon_id(self) -> int | None:
        value = self.pokemon_combo.currentData()
        return int(value) if value is not None else None


class PokemonConfigDialog(QDialog):
    """Editor de nivel, habilidad, naturaleza, IV/EV, objeto y movimientos."""

    def __init__(
        self,
        details: dict,
        objects: list[dict],
        compatible_moves: list[dict],
        parent: QWidget | None = None,
        *,
        rules=None,
    ):
        super().__init__(parent)
        self.setObjectName("pokemonConfigDialog")
        assets_dir = Path(__file__).resolve().parent / "assets"
        spin_up_image = (assets_dir / "spin_up.png").as_posix()
        spin_down_image = (assets_dir / "spin_down.png").as_posix()
        self.setStyleSheet(
            "QDialog#pokemonConfigDialog { background: #f2f5fa; color: #172033; }"
            "QDialog#pokemonConfigDialog QLabel { color: #1f2a3d; background: transparent; }"
            "QDialog#pokemonConfigDialog QWidget#configTabPage { background: #ffffff; }"
            "QDialog#pokemonConfigDialog QTabWidget::pane { background: #ffffff; "
            "border: 1px solid #d5deeb; border-radius: 8px; top: -1px; }"
            "QDialog#pokemonConfigDialog QTabBar::tab { background: #e7edf5; "
            "color: #26364f; padding: 10px 16px; margin-right: 3px; "
            "border: 1px solid #d5deeb; border-bottom: none; border-top-left-radius: 7px; "
            "border-top-right-radius: 7px; }"
            "QDialog#pokemonConfigDialog QTabBar::tab:selected { background: #ffffff; "
            "color: #1d376b; font-weight: 700; }"
            "QDialog#pokemonConfigDialog QGroupBox { background: #ffffff; "
            "color: #1f2a3d; border: 1px solid #d5deeb; border-radius: 9px; "
            "margin-top: 12px; padding: 12px; font-weight: 700; }"
            "QDialog#pokemonConfigDialog QGroupBox::title { subcontrol-origin: margin; "
            "left: 12px; padding: 0 5px; color: #263b63; }"
            "QDialog#pokemonConfigDialog QComboBox { background: #ffffff; color: #172033; "
            "border: 1px solid #bdc9da; border-radius: 6px; padding: 7px 9px; "
            "selection-background-color: #4058a8; selection-color: #ffffff; }"
            "QDialog#pokemonConfigDialog QSpinBox { background: #ffffff; color: #172033; "
            "border: 1px solid #bdc9da; border-radius: 6px; padding: 6px 29px 6px 9px; "
            "selection-background-color: #4058a8; selection-color: #ffffff; min-height: 22px; }"
            "QDialog#pokemonConfigDialog QSpinBox::up-button { "
            "subcontrol-origin: border; subcontrol-position: top right; "
            "width: 25px; border-left: 1px solid #bdc9da; "
            "border-bottom: 1px solid #bdc9da; border-top-right-radius: 5px; "
            "background: #e8eef7; }"
            "QDialog#pokemonConfigDialog QSpinBox::down-button { "
            "subcontrol-origin: border; subcontrol-position: bottom right; "
            "width: 25px; border-left: 1px solid #bdc9da; "
            "border-bottom-right-radius: 5px; background: #e8eef7; }"
            f'QDialog#pokemonConfigDialog QSpinBox::up-arrow {{ image: url("{spin_up_image}"); width: 10px; height: 10px; }}'
            f'QDialog#pokemonConfigDialog QSpinBox::down-arrow {{ image: url("{spin_down_image}"); width: 10px; height: 10px; }}'
            "QDialog#pokemonConfigDialog QSpinBox::up-button:hover, "
            "QDialog#pokemonConfigDialog QSpinBox::down-button:hover { background: #d7e2f2; }"
            "QDialog#pokemonConfigDialog QComboBox QAbstractItemView { background: #ffffff; "
            "color: #172033; selection-background-color: #dce6fa; "
            "selection-color: #172033; border: 1px solid #bdc9da; }"
            "QDialog#pokemonConfigDialog QScrollArea { background: #ffffff; }"
        )
        self.details = details
        self.objects = objects
        self.compatible_moves = compatible_moves
        self.calculator = CalculadoraEstadisticas()
        self.rules = rules
        self.max_level = getattr(rules, "nivel_maximo", 100)
        self.max_ev_per_stat = getattr(rules, "ev_maximo_estadistica", 252)
        self.max_total_evs = getattr(rules, "ev_maximo_total", 510)
        self.min_level = getattr(rules, "nivel_minimo", 1)
        self.min_iv = getattr(rules, "iv_minimo", 0)
        self.max_iv = getattr(rules, "iv_maximo", 31)
        self.iv_spins: dict[str, QSpinBox] = {}
        self.ev_spins: dict[str, QSpinBox] = {}
        self.move_combos: dict[int, QComboBox] = {}
        self.stat_preview: dict[str, QLabel] = {}

        self.setWindowTitle(f"Configurar {details['nombre']}")
        self.setMinimumSize(680, 650)
        self.resize(760, 720)

        root = QVBoxLayout(self)
        heading = QLabel(
            f"N.º {details['num_pokedex']:03d} · {details['nombre']} · "
            f"{details['tipo1']} {('/ ' + details['tipo2']) if details.get('tipo2') else ''}"
        )
        heading.setStyleSheet("font-size: 16px; font-weight: 750; color: #26314b; padding: 4px;")
        root.addWidget(heading)

        self.tabs = QTabWidget(self)
        self.tabs.addTab(self._build_general_tab(), "General")
        self.tabs.addTab(self._build_stats_tab(), "IV / EV y estadísticas")
        self.tabs.addTab(self._build_item_tab(), "Objeto")
        self.tabs.addTab(self._build_moves_tab(), "Movimientos")
        root.addWidget(self.tabs, 1)

        add_accept_cancel_buttons(self, root, self._validate_and_accept)
        self._update_preview()

    @staticmethod
    def _configure_spinbox(spin: QSpinBox) -> None:
        """Fuerza los botones y flechas nativos de incremento/decremento visibles."""
        spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.UpDownArrows)
        spin.setAccelerated(True)
        spin.setMinimumHeight(36)
        spin.setKeyboardTracking(False)

    def _build_general_tab(self) -> QWidget:
        page = QWidget()
        page.setObjectName("configTabPage")
        form = QFormLayout(page)
        form.setContentsMargins(18, 18, 18, 18)
        form.setVerticalSpacing(14)

        self.level_spin = QSpinBox()
        self._configure_spinbox(self.level_spin)
        self.level_spin.setRange(self.min_level, self.max_level)
        self.level_spin.setValue(int(self.details.get("nivel", 50)))
        self.level_spin.setObjectName("formInput")
        self.level_spin.valueChanged.connect(self._update_preview)

        # La lista se construye exclusivamente con las habilidades de esta especie.
        ability_options = []
        seen_abilities = set()
        for key in ("habilidad1", "habilidad2", "habilidad_oculta"):
            ability = self.details.get(key)
            if isinstance(ability, str) and ability.strip():
                ability = ability.strip()
                normalized = ability.casefold()
                if normalized not in seen_abilities:
                    ability_options.append(ability)
                    seen_abilities.add(normalized)

        self.ability_combo = QComboBox()
        self.ability_combo.setObjectName("formInput")
        self.ability_combo.addItem("Sin habilidad asignada", None)
        for ability in ability_options:
            self.ability_combo.addItem(ability, ability)

        current_ability = self.details.get("habilidad")
        ability_index = self.ability_combo.findData(current_ability)
        self.ability_combo.setCurrentIndex(ability_index if ability_index >= 0 else 0)
        if not ability_options:
            self.ability_combo.setEnabled(False)
            self.ability_combo.setToolTip(
                "Esta especie no tiene habilidades registradas en el catálogo."
            )

        self.nature_combo = QComboBox()
        self.nature_combo.setObjectName("formInput")
        self.nature_combo.addItem("Sin especificar (neutra)", None)
        for nature in NATURALEZAS:
            self.nature_combo.addItem(nature, nature)
        current_nature = self.details.get("naturaleza")
        index = self.nature_combo.findData(current_nature)
        self.nature_combo.setCurrentIndex(index if index >= 0 else 0)
        self.nature_combo.currentIndexChanged.connect(self._update_preview)

        form.addRow("Nivel", self.level_spin)
        form.addRow("Habilidad", self.ability_combo)
        if not ability_options:
            ability_note = QLabel("No hay habilidades registradas para esta especie.")
            ability_note.setWordWrap(True)
            ability_note.setObjectName("mutedText")
            form.addRow(ability_note)
        form.addRow("Naturaleza", self.nature_combo)
        note = QLabel("El cálculo de estadísticas usa el perfil configurado en config/reglas_juego.json.")
        note.setWordWrap(True)
        note.setObjectName("mutedText")
        form.addRow(note)
        return page

    def _build_stats_tab(self) -> QWidget:
        page = QWidget()
        page.setObjectName("configTabPage")
        root = QVBoxLayout(page)
        root.setContentsMargins(15, 15, 15, 15)
        root.setSpacing(12)

        editor = QGroupBox("Valores individuales")
        grid = QGridLayout(editor)
        grid.addWidget(QLabel("Estadística"), 0, 0)
        grid.addWidget(QLabel("IV (0–31)"), 0, 1)
        grid.addWidget(QLabel("EV (0–252)"), 0, 2)
        ivs = self.details.get("ivs", {})
        evs = self.details.get("evs", {})

        for row, stat in enumerate(STAT_KEYS, start=1):
            grid.addWidget(QLabel(STAT_LABELS[stat]), row, 0)
            iv_spin = QSpinBox()
            self._configure_spinbox(iv_spin)
            iv_spin.setRange(self.min_iv, self.max_iv)
            iv_spin.setValue(int(ivs.get(stat, 0)))
            iv_spin.valueChanged.connect(self._update_preview)
            self.iv_spins[stat] = iv_spin
            grid.addWidget(iv_spin, row, 1)

            ev_spin = QSpinBox()
            self._configure_spinbox(ev_spin)
            ev_spin.setRange(0, self.max_ev_per_stat)
            ev_spin.setValue(int(evs.get(stat, 0)))
            ev_spin.valueChanged.connect(self._update_preview)
            self.ev_spins[stat] = ev_spin
            grid.addWidget(ev_spin, row, 2)

        root.addWidget(editor)
        self.ev_total_label = QLabel()
        self.ev_total_label.setObjectName("mutedText")
        root.addWidget(self.ev_total_label)

        preview_group = QGroupBox("Estadísticas finales calculadas")
        preview_grid = QGridLayout(preview_group)
        for row, stat in enumerate(STAT_KEYS):
            preview_grid.addWidget(QLabel(STAT_LABELS[stat]), row // 3, (row % 3) * 2)
            value = QLabel("—")
            value.setStyleSheet("font-size: 16px; font-weight: 750; color: #4058a8;")
            self.stat_preview[stat] = value
            preview_grid.addWidget(value, row // 3, (row % 3) * 2 + 1)
        root.addWidget(preview_group)
        root.addStretch(1)
        return page

    def _build_item_tab(self) -> QWidget:
        page = QWidget()
        page.setObjectName("configTabPage")
        form = QFormLayout(page)
        form.setContentsMargins(18, 18, 18, 18)
        self.item_combo = QComboBox()
        self.item_combo.setObjectName("formInput")
        self.item_combo.addItem("Sin objeto equipado", None)
        for item in self.objects:
            label = item["nombre"]
            if item.get("categoria"):
                label += f" · {item['categoria']}"
            self.item_combo.addItem(label, item["id"])
        current_item = self.details.get("objeto_id")
        index = self.item_combo.findData(current_item)
        self.item_combo.setCurrentIndex(index if index >= 0 else 0)
        form.addRow("Objeto equipado", self.item_combo)
        return page

    def _build_moves_tab(self) -> QWidget:
        page = QWidget()
        page.setObjectName("configTabPage")
        root = QVBoxLayout(page)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)
        form = QFormLayout()
        existing = {entry["slot"]: entry["movimiento_id"] for entry in self.details.get("movimientos", [])}
        for slot in range(1, 5):
            combo = QComboBox()
            combo.setObjectName("formInput")
            combo.addItem("Sin movimiento", None)
            for move in self.compatible_moves:
                label = f"{move['nombre']} · {move['tipo']}"
                if move.get("categoria"):
                    label += f" · {move['categoria']}"
                combo.addItem(label, move["id"])
            index = combo.findData(existing.get(slot))
            combo.setCurrentIndex(index if index >= 0 else 0)
            self.move_combos[slot] = combo
            form.addRow(f"Posición {slot}", combo)
        root.addLayout(form)
        if not self.compatible_moves:
            info = QLabel(
                "No hay movimientos compatibles cargados para esta especie. "
                "Importa primero el catálogo de aprendizajes (especie–movimiento)."
            )
            info.setWordWrap(True)
            info.setObjectName("mutedText")
            root.addWidget(info)
        root.addStretch(1)
        return page

    def _current_ivs(self) -> dict[str, int]:
        return {key: widget.value() for key, widget in self.iv_spins.items()}

    def _current_evs(self) -> dict[str, int]:
        return {key: widget.value() for key, widget in self.ev_spins.items()}

    def _update_preview(self, *_args) -> None:
        if len(self.iv_spins) != 6 or len(self.ev_spins) != 6:
            return
        total_evs = sum(self._current_evs().values())
        self.ev_total_label.setText(
            f"EV asignados: {total_evs} / {self.max_total_evs} "
            f"(máximo por estadística: {self.max_ev_per_stat})"
        )
        nature = self.nature_combo.currentData()
        try:
            calculated = self.calculator.calcular(
                self.details["estadisticas_base"],
                self._current_ivs(),
                self._current_evs(),
                self.level_spin.value(),
                nature,
            )
            for stat, value in calculated.items():
                self.stat_preview[stat].setText(str(value))
        except (KeyError, TypeError, ValueError):
            for value in self.stat_preview.values():
                value.setText("—")

    def values(self) -> dict:
        moves = [
            {"slot": slot, "movimiento_id": combo.currentData()}
            for slot, combo in self.move_combos.items()
            if combo.currentData() is not None
        ]
        return {
            "nivel": self.level_spin.value(),
            "habilidad": self.ability_combo.currentData(),
            "naturaleza": self.nature_combo.currentData(),
            "ivs": self._current_ivs(),
            "evs": self._current_evs(),
            "objeto_id": self.item_combo.currentData(),
            "movimientos": moves,
        }

    def _validate_and_accept(self) -> None:
        total_evs = sum(self._current_evs().values())
        if total_evs > self.max_total_evs:
            QMessageBox.warning(
                self, "Límite de EV superado",
                f"La suma de EV es {total_evs}. El máximo configurado es {self.max_total_evs}.",
            )
            self.tabs.setCurrentIndex(1)
            return
        self.accept()
