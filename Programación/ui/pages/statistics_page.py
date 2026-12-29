"""Vista de informes semanales de actividad para el Administrador."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget, QHeaderView,
)


class StatisticsPage(QWidget):
    generate_requested = Signal()

    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 0)
        root.setSpacing(14)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel("Estadísticas de uso")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Informe de actividad de los últimos siete días.")
        subtitle.setObjectName("pageSubtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles, 1)

        self.generate_button = QPushButton("Generar informe semanal")
        self.generate_button.setObjectName("primaryButton")
        self.generate_button.setMinimumHeight(40)
        self.generate_button.clicked.connect(self.generate_requested.emit)
        header.addWidget(self.generate_button)
        root.addLayout(header)

        self.access_label = QLabel("Los informes semanales están reservados al Administrador.")
        self.access_label.setObjectName("mutedText")
        self.access_label.setWordWrap(True)
        root.addWidget(self.access_label)

        self.summary = QLabel("Todavía no se ha generado ningún informe.")
        self.summary.setObjectName("panelTitle")
        self.summary.setStyleSheet("background: white; border: 1px solid #e8ebf2; border-radius: 10px; padding: 14px;")
        root.addWidget(self.summary)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        self.pokemon_table = self._make_table("Pokémon más utilizados")
        self.objects_table = self._make_table("Objetos más utilizados")
        self.moves_table = self._make_table("Movimientos más utilizados")
        grid.addWidget(self.pokemon_table[0], 0, 0)
        grid.addWidget(self.objects_table[0], 0, 1)
        grid.addWidget(self.moves_table[0], 1, 0, 1, 2)
        root.addLayout(grid, 1)

    @staticmethod
    def _make_table(title_text: str):
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 14)
        title = QLabel(title_text)
        title.setObjectName("panelTitle")
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels(["Nombre", "Usos"])
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        table.setMinimumHeight(150)
        layout.addWidget(title)
        layout.addWidget(table)
        return panel, table

    def set_access_allowed(self, allowed: bool) -> None:
        self.generate_button.setEnabled(allowed)
        if allowed:
            self.access_label.setText("Acceso de Administrador: puedes generar informes semanales de uso.")
        else:
            self.access_label.setText("Acceso restringido. Cambia el rol local a Administrador para generar informes.")

    @staticmethod
    def _fill_table(table: QTableWidget, rows: list[dict]) -> None:
        table.setRowCount(0)
        for entry in rows:
            row = table.rowCount()
            table.insertRow(row)
            for col, value in enumerate((entry.get("nombre", ""), entry.get("usos", 0))):
                item = QTableWidgetItem(str(value))
                if col == 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                table.setItem(row, col, item)

    def set_report(self, report: dict) -> None:
        total = report.get("total_eventos", 0)
        self.summary.setText(
            f"Periodo: {report.get('inicio', '')} — {report.get('fin', '')}     |     "
            f"Eventos registrados: {total}"
        )
        self._fill_table(self.pokemon_table[1], report.get("pokemon_mas_usados", []))
        self._fill_table(self.objects_table[1], report.get("objetos_mas_usados", []))
        self._fill_table(self.moves_table[1], report.get("movimientos_mas_usados", []))
