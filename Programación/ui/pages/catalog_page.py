"""Página reutilizable para listados y acciones sobre registros."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.components import EmptyState, PageHeader


class CatalogPage(QWidget):
    action_requested = Signal(str)
    record_action_requested = Signal(str, int)
    global_action_requested = Signal(str)
    record_double_clicked = Signal(int)

    def __init__(
        self,
        section_key: str,
        title: str,
        subtitle: str,
        columns: list[str],
        action_text: str | None = None,
        empty_title: str = "Todavía no hay registros",
        empty_message: str = "Los datos se mostrarán aquí cuando conectemos esta pantalla con la base de datos.",
        empty_symbol: str = "◇",
    ):
        super().__init__()
        self.section_key = section_key
        self._columns = columns
        self._record_buttons: list[QPushButton] = []
        self._record_buttons_by_action: dict[str, QPushButton] = {}
        self._record_action_available: dict[str, bool] = {}
        self._global_buttons: list[QPushButton] = []
        self._admin_controls_enabled = True

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 0)
        root.setSpacing(15)

        self.header = PageHeader(title, subtitle, action_text)
        self.header.action_clicked.connect(lambda: self.action_requested.emit(self.section_key))
        root.addWidget(self.header)

        self.info = QLabel("Los datos se conectarán a SQLite.")
        self.info.setObjectName("mutedText")
        root.addWidget(self.info)

        self.actions_widget = QWidget()
        self.actions_layout = QHBoxLayout(self.actions_widget)
        self.actions_layout.setContentsMargins(0, 0, 0, 0)
        self.actions_layout.setSpacing(8)
        self.actions_layout.addStretch(1)
        self.actions_widget.setVisible(False)
        root.addWidget(self.actions_widget)

        self.table = QTableWidget(0, len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setWordWrap(True)
        self.table.setToolTip("Haz doble clic en una fila para consultar todos sus detalles.")
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumHeight(270)
        self.table.itemSelectionChanged.connect(self._update_action_states)
        self.table.itemDoubleClicked.connect(self._on_item_double_clicked)
        root.addWidget(self.table, 1)

        self.empty_state = EmptyState(empty_title, empty_message, empty_symbol)
        self.empty_state.setMinimumHeight(150)
        root.addWidget(self.empty_state)

    @property
    def selected_record_id(self) -> int | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        value = item.data(Qt.ItemDataRole.UserRole)
        return int(value) if value is not None else None

    def configure_columns(self, widths: dict[int, int], *, stretch_last: bool = True) -> None:
        """Configura anchos mínimos/prácticos para tablas con columnas descriptivas."""
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(stretch_last)
        for column, width in widths.items():
            if 0 <= column < self.table.columnCount():
                self.table.setColumnWidth(column, width)

    def _on_item_double_clicked(self, item: QTableWidgetItem) -> None:
        row = item.row()
        first_item = self.table.item(row, 0)
        if first_item is None:
            return
        record_id = first_item.data(Qt.ItemDataRole.UserRole)
        if record_id is not None:
            self.record_double_clicked.emit(int(record_id))

    def add_record_action(self, label: str, action: str) -> QPushButton:
        button = QPushButton(label)
        button.setObjectName("secondaryButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setEnabled(False)
        button.clicked.connect(lambda _checked=False, key=action: self._emit_record_action(key))
        self.actions_layout.insertWidget(self.actions_layout.count() - 1, button)
        self._record_buttons.append(button)
        self._record_buttons_by_action[action] = button
        self._record_action_available[action] = True
        self.actions_widget.setVisible(True)
        return button

    def add_global_action(self, label: str, action: str) -> QPushButton:
        """Añade una acción que no depende de seleccionar una fila de la tabla."""
        button = QPushButton(label)
        button.setObjectName("secondaryButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda _checked=False, key=action: self.global_action_requested.emit(key))
        self.actions_layout.insertWidget(self.actions_layout.count() - 1, button)
        self._global_buttons.append(button)
        self.actions_widget.setVisible(True)
        return button

    def set_record_action_available(self, action: str, available: bool) -> None:
        """Añade una condición adicional para habilitar una acción con fila seleccionada."""
        if action not in self._record_buttons_by_action:
            raise KeyError(f"Acción desconocida: {action}")
        self._record_action_available[action] = bool(available)
        self._update_action_states()

    def _emit_record_action(self, action: str) -> None:
        record_id = self.selected_record_id
        if record_id is not None:
            self.record_action_requested.emit(action, record_id)

    def _update_action_states(self) -> None:
        has_selection = self.selected_record_id is not None
        for action, button in self._record_buttons_by_action.items():
            enabled = has_selection and self._admin_controls_enabled and self._record_action_available.get(action, True)
            button.setEnabled(enabled)

    def set_info(self, message: str) -> None:
        self.info.setText(message)

    def set_records(self, records: list[tuple[int, list[object]]]) -> None:
        """Carga filas y conserva el ID de la entidad en Qt.UserRole de la primera columna."""
        self.table.setRowCount(0)
        for record_id, row_values in records:
            row_index = self.table.rowCount()
            self.table.insertRow(row_index)
            for column_index, value in enumerate(row_values[: len(self._columns)]):
                item = QTableWidgetItem("" if value is None else str(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setToolTip("" if value is None else str(value))
                if column_index == 0:
                    item.setData(Qt.ItemDataRole.UserRole, record_id)
                self.table.setItem(row_index, column_index, item)
        self.table.resizeRowsToContents()
        self._update_empty_state()
        self._update_action_states()

    def set_rows(self, rows: list[list[object]]) -> None:
        """Carga filas sin ID interno, para catálogos informativos."""
        self.table.setRowCount(0)
        for row_values in rows:
            row_index = self.table.rowCount()
            self.table.insertRow(row_index)
            for column_index, value in enumerate(row_values[: len(self._columns)]):
                item = QTableWidgetItem("" if value is None else str(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setToolTip("" if value is None else str(value))
                self.table.setItem(row_index, column_index, item)
        self.table.resizeRowsToContents()
        self._update_empty_state()
        self._update_action_states()

    def _update_empty_state(self) -> None:
        has_rows = self.table.rowCount() > 0
        self.table.setVisible(has_rows)
        self.empty_state.setVisible(not has_rows)

    def filter_rows(self, query: str) -> None:
        normalized = query.strip().casefold()
        visible_count = 0
        for row in range(self.table.rowCount()):
            row_text = " ".join(
                self.table.item(row, col).text()
                for col in range(self.table.columnCount())
                if self.table.item(row, col) is not None
            ).casefold()
            visible = not normalized or normalized in row_text
            self.table.setRowHidden(row, not visible)
            if visible:
                visible_count += 1
        if self.table.rowCount():
            self.empty_state.setVisible(visible_count == 0)
            title = self.empty_state.findChild(QLabel, "emptyTitle")
            if title is not None:
                title.setText("No hay coincidencias" if visible_count == 0 else "Todavía no hay registros")
        else:
            self.empty_state.setVisible(True)
    def set_admin_controls_enabled(self, enabled: bool) -> None:
        """Habilita/deshabilita alta y acciones de catálogo reservadas al administrador."""
        self._admin_controls_enabled = bool(enabled)
        if self.header.action_button is not None:
            self.header.action_button.setEnabled(self._admin_controls_enabled)
        self._update_action_states()

