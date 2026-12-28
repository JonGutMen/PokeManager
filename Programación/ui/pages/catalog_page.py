"""Página reutilizable para listados de entidades."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QLabel, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from ui.components import EmptyState, PageHeader


class CatalogPage(QWidget):
    action_requested = Signal(str)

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

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 0)
        root.setSpacing(15)

        self.header = PageHeader(title, subtitle, action_text)
        self.header.action_clicked.connect(lambda: self.action_requested.emit(self.section_key))
        root.addWidget(self.header)

        self.info = QLabel("Los datos se conectarán a SQLite en la fase de repositorios y controladores.")
        self.info.setObjectName("mutedText")
        root.addWidget(self.info)

        self.table = QTableWidget(0, len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumHeight(270)
        root.addWidget(self.table, 1)

        self.empty_state = EmptyState(empty_title, empty_message, empty_symbol)
        self.empty_state.setMinimumHeight(150)
        root.addWidget(self.empty_state)

    def set_rows(self, rows: list[list[object]]) -> None:
        """Carga filas en la tabla; se utilizará al conectar los repositorios en fase 4."""
        self.table.setRowCount(0)
        for row_values in rows:
            row_index = self.table.rowCount()
            self.table.insertRow(row_index)
            for column_index, value in enumerate(row_values[: len(self._columns)]):
                item = QTableWidgetItem("" if value is None else str(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row_index, column_index, item)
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
            if visible_count == 0:
                self.empty_state.findChild(QLabel, "emptyTitle").setText("No hay coincidencias")
            else:
                self.empty_state.findChild(QLabel, "emptyTitle").setText("Todavía no hay registros")
