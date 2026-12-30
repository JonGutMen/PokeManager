"""Diálogos de la Fase 7: filtros, comparación y pegado de equipos."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.dialogs import add_accept_cancel_buttons


def _apply_light_combo_style(combo: QComboBox) -> None:
    """Fuerza una lista desplegable clara y legible, independientemente del tema de Windows."""
    combo.setObjectName("formInput")
    combo.setMinimumHeight(40)
    combo.setStyleSheet(
        "QComboBox#formInput { background: #ffffff; color: #20283a; "
        "border: 1px solid #d5dce8; border-radius: 8px; padding: 7px 10px; "
        "selection-background-color: #e8edff; selection-color: #263b7a; }"
        "QComboBox#formInput::drop-down { width: 26px; border-left: 1px solid #d5dce8; "
        "background: #f1f4fa; border-top-right-radius: 7px; border-bottom-right-radius: 7px; }"
    )
    palette = combo.palette()
    palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Window, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#20283a"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#20283a"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#e8edff"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#263b7a"))
    combo.setPalette(palette)

    # El desplegable es una vista independiente en varios estilos de Qt/Windows.
    view = combo.view()
    view.setPalette(palette)
    view.setStyleSheet(
        "QAbstractItemView { background: #ffffff; color: #20283a; "
        "selection-background-color: #e8edff; selection-color: #263b7a; "
        "border: 1px solid #d5dce8; outline: 0; padding: 4px; }"
        "QAbstractItemView::item { min-height: 30px; padding: 6px 9px; color: #20283a; }"
        "QAbstractItemView::item:hover { background: #f1f4fb; color: #20283a; }"
    )


class PasteTeamDialog(QDialog):
    """Pide el nombre que tendrá la copia pegada en el entrenador seleccionado."""

    def __init__(self, source_name: str, trainer_name: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Pegar equipo copiado")
        self.setMinimumWidth(440)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(14)
        info = QLabel(
            f"Se creará una copia de '{source_name}' para el entrenador '{trainer_name}'. "
            "Los Pokémon y sus configuraciones tendrán nuevos identificadores."
        )
        info.setWordWrap(True)
        root.addWidget(info)
        form = QFormLayout()
        self.name_edit = QLineEdit(f"{source_name} (copia)")
        self.name_edit.setObjectName("formInput")
        form.addRow("Nombre del nuevo equipo", self.name_edit)
        root.addLayout(form)
        add_accept_cancel_buttons(self, root, self._validate_and_accept)

    def team_name(self) -> str:
        return self.name_edit.text().strip()

    def _validate_and_accept(self) -> None:
        if not self.team_name():
            QMessageBox.warning(self, "Campo obligatorio", "Introduce un nombre para el nuevo equipo.")
            return
        self.accept()


class FilterPokemonDialog(QDialog):
    """Permite filtrar Pokémon configurados por generación, tipo y nivel."""

    def __init__(self, species: list[dict], max_level: int = 100, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Filtrar Pokémon")
        self.setMinimumWidth(470)
        max_level = max(1, int(max_level))

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(14)
        description = QLabel(
            "Los filtros se aplican a los Pokémon configurados que están incluidos en los equipos de los entrenadores."
        )
        description.setWordWrap(True)
        root.addWidget(description)

        form = QFormLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setObjectName("formInput")
        self.search_edit.setPlaceholderText("Nombre o número de Pokédex (opcional)")
        form.addRow("Buscar", self.search_edit)

        self.generation_combo = QComboBox()
        _apply_light_combo_style(self.generation_combo)
        self.generation_combo.addItem("Todas las generaciones", None)
        generations = sorted({int(item["generacion"]) for item in species if item.get("generacion")})
        for generation in generations:
            self.generation_combo.addItem(f"Generación {generation}", generation)
        form.addRow("Generación", self.generation_combo)

        self.type_combo = QComboBox()
        _apply_light_combo_style(self.type_combo)
        self.type_combo.addItem("Todos los tipos", None)
        types = sorted({
            str(value).strip()
            for item in species
            for value in (item.get("tipo1"), item.get("tipo2"))
            if value and str(value).strip()
        }, key=str.casefold)
        for pokemon_type in types:
            self.type_combo.addItem(pokemon_type, pokemon_type)
        form.addRow("Tipo", self.type_combo)

        level_row = QHBoxLayout()
        self.min_level = QSpinBox()
        self.min_level.setRange(1, max_level)
        self.min_level.setValue(1)
        self.min_level.setObjectName("formInput")
        self.max_level = QSpinBox()
        self.max_level.setRange(1, max_level)
        self.max_level.setValue(max_level)
        self.max_level.setObjectName("formInput")
        level_row.addWidget(QLabel("Desde"))
        level_row.addWidget(self.min_level)
        level_row.addSpacing(12)
        level_row.addWidget(QLabel("Hasta"))
        level_row.addWidget(self.max_level)
        form.addRow("Rango de nivel", level_row)
        root.addLayout(form)
        add_accept_cancel_buttons(self, root, self._validate_and_accept)

    def filters(self) -> dict:
        return {
            "busqueda": self.search_edit.text().strip() or None,
            "generacion": self.generation_combo.currentData(),
            "tipo": self.type_combo.currentData(),
            "nivel_minimo": self.min_level.value(),
            "nivel_maximo": self.max_level.value(),
        }

    def _validate_and_accept(self) -> None:
        if self.min_level.value() > self.max_level.value():
            QMessageBox.warning(self, "Rango no válido", "El nivel mínimo no puede superar al nivel máximo.")
            return
        self.accept()


class FilteredPokemonResultsDialog(QDialog):
    """Muestra los Pokémon que cumplen los criterios de filtrado."""

    def __init__(self, records: list[dict], parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Resultados del filtro")
        self.resize(850, 480)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(12)
        label = QLabel(f"Se han encontrado {len(records)} Pokémon configurado(s).")
        label.setObjectName("mutedText")
        root.addWidget(label)
        columns = ["N.º Pokédex", "Pokémon", "Tipo", "Generación", "Nivel", "Equipo", "Entrenador"]
        self.table = QTableWidget(len(records), len(columns), self)
        self.table.setHorizontalHeaderLabels(columns)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        for row, item in enumerate(records):
            values = [
                item["num_pokedex"], item["nombre"],
                " / ".join(value for value in (item.get("tipo1"), item.get("tipo2")) if value),
                item.get("generacion") or "—", item["nivel"], item["equipo"], item["entrenador"],
            ]
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(str(value)))
        root.addWidget(self.table, 1)
        add_accept_cancel_buttons(self, root, self.accept, accept_text="Aceptar")


class ComparePokemonDialog(QDialog):
    """Selecciona dos especies y presenta una comparación de estadísticas base."""

    def __init__(self, species: list[dict], compare_callback, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Comparar Pokémon")
        # Dar espacio suficiente a los nombres de las estadísticas y encabezados.
        self.setMinimumSize(850, 560)
        self.resize(980, 620)
        self.compare_callback = compare_callback
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(12)

        form = QGridLayout()
        self.first_combo = QComboBox()
        self.second_combo = QComboBox()
        _apply_light_combo_style(self.first_combo)
        _apply_light_combo_style(self.second_combo)
        for item in species:
            label = f"N.º {item['num_pokedex']:03d} · {item['nombre']}"
            self.first_combo.addItem(label, int(item["num_pokedex"]))
            self.second_combo.addItem(label, int(item["num_pokedex"]))
        if self.second_combo.count() > 1:
            self.second_combo.setCurrentIndex(1)
        form.addWidget(QLabel("Primer Pokémon"), 0, 0)
        form.addWidget(self.first_combo, 0, 1)
        form.addWidget(QLabel("Segundo Pokémon"), 1, 0)
        form.addWidget(self.second_combo, 1, 1)
        root.addLayout(form)

        self.compare_button = QPushButton("Comparar estadísticas")
        self.compare_button.setObjectName("primaryButton")
        self.compare_button.clicked.connect(self._compare)
        self.compare_button.setEnabled(len(species) >= 2)
        root.addWidget(self.compare_button, 0, Qt.AlignmentFlag.AlignRight)

        self.result_label = QLabel("Selecciona dos especies diferentes y pulsa Comparar estadísticas.")
        self.result_label.setWordWrap(True)
        self.result_label.setObjectName("mutedText")
        root.addWidget(self.result_label)

        self.table = QTableWidget(6, 4, self)
        self.table.setHorizontalHeaderLabels(["Estadística", "Primer Pokémon", "Segundo Pokémon", "Diferencia (1 − 2)"])
        # QTableWidget/QTableView oculta el encabezado vertical a través de su objeto header.
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumWidth(790)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        header = self.table.horizontalHeader()
        header.setMinimumSectionSize(135)
        header.setDefaultSectionSize(165)
        header.setStretchLastSection(True)
        # Anchos iniciales: dan espacio a "Defensa especial" y a los encabezados.
        self.table.setColumnWidth(0, 190)  # Estadística
        self.table.setColumnWidth(1, 170)  # Primer Pokémon
        self.table.setColumnWidth(2, 170)  # Segundo Pokémon
        self.table.setColumnWidth(3, 220)  # Diferencia
        self.table.setRowCount(0)
        root.addWidget(self.table, 1)
        add_accept_cancel_buttons(self, root, self.accept, accept_text="Cerrar")

    def _compare(self) -> None:
        first = self.first_combo.currentData()
        second = self.second_combo.currentData()
        if first is None or second is None:
            QMessageBox.warning(self, "Selección incompleta", "Selecciona dos especies.")
            return
        try:
            result = self.compare_callback(int(first), int(second))
        except Exception as exc:
            QMessageBox.warning(self, "No se pudo comparar", str(exc))
            return

        one = result["pokemon1"]
        two = result["pokemon2"]
        self.result_label.setText(
            f"N.º {one['num_pokedex']:03d} {one['nombre']} "
            f"({one['tipo1']}{' / ' + one['tipo2'] if one.get('tipo2') else ''})  ·  "
            f"N.º {two['num_pokedex']:03d} {two['nombre']} "
            f"({two['tipo1']}{' / ' + two['tipo2'] if two.get('tipo2') else ''})"
        )
        stats = result["estadisticas"]
        self.table.setRowCount(len(stats))
        for row, stat in enumerate(stats):
            values = [stat["estadistica"], stat["pokemon1"], stat["pokemon2"], stat["diferencia"]]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                if column == 3 and stat["diferencia"] > 0:
                    cell.setForeground(Qt.GlobalColor.darkGreen)
                elif column == 3 and stat["diferencia"] < 0:
                    cell.setForeground(Qt.GlobalColor.darkRed)
                self.table.setItem(row, column, cell)
