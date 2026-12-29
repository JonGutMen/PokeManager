"""Página de inicio de PokéManager."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ui.components import StatCard


class DashboardPage(QWidget):
    navigate_requested = Signal(str)

    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 0)
        root.setSpacing(18)

        welcome = QFrame()
        welcome.setObjectName("welcomeCard")
        welcome_layout = QVBoxLayout(welcome)
        welcome_layout.setContentsMargins(25, 23, 25, 23)
        welcome_layout.setSpacing(8)
        title = QLabel("Tu centro de gestión Pokémon")
        title.setObjectName("welcomeTitle")
        description = QLabel(
            "Organiza entrenadores y equipos, consulta la Pokédex y prepara las configuraciones de tus Pokémon."
        )
        description.setObjectName("welcomeText")
        description.setWordWrap(True)
        welcome_layout.addWidget(title)
        welcome_layout.addWidget(description)
        root.addWidget(welcome)

        stats = QGridLayout()
        stats.setHorizontalSpacing(12)
        stats.setVerticalSpacing(12)
        stats.addWidget(StatCard("ENTRENADORES", "—", "Se cargarán desde SQLite", "#536bc0"), 0, 0)
        stats.addWidget(StatCard("EQUIPOS", "—", "Equipos de tus entrenadores", "#169b87"), 0, 1)
        stats.addWidget(StatCard("ESPECIES", "—", "Registros de la Pokédex", "#a16ac8"), 0, 2)
        stats.addWidget(StatCard("MOVIMIENTOS", "—", "Catálogo de movimientos", "#d18a42"), 0, 3)
        root.addLayout(stats)

        lower = QHBoxLayout()
        lower.setSpacing(14)

        quick_panel = QFrame()
        quick_panel.setObjectName("panel")
        quick_layout = QVBoxLayout(quick_panel)
        quick_layout.setContentsMargins(19, 17, 19, 17)
        quick_layout.setSpacing(12)
        quick_title = QLabel("Accesos rápidos")
        quick_title.setObjectName("panelTitle")
        quick_layout.addWidget(quick_title)
        quick_layout.addWidget(self._quick_button("♟   Gestionar entrenadores", "trainers"))
        quick_layout.addWidget(self._quick_button("▦   Organizar equipos", "teams"))
        quick_layout.addWidget(self._quick_button("⌕   Consultar Pokédex", "pokedex"))
        quick_layout.addStretch(1)

        activity_panel = QFrame()
        activity_panel.setObjectName("panel")
        activity_layout = QVBoxLayout(activity_panel)
        activity_layout.setContentsMargins(19, 17, 19, 17)
        activity_layout.setSpacing(10)
        activity_title = QLabel("Actividad reciente")
        activity_title.setObjectName("panelTitle")
        activity_layout.addWidget(activity_title)
        self.activity_text = QLabel("Todavía no hay actividad registrada.")
        activity_text = self.activity_text
        activity_text.setObjectName("mutedText")
        activity_text.setWordWrap(True)
        activity_layout.addWidget(activity_text)
        activity_layout.addStretch(1)

        lower.addWidget(quick_panel, 1)
        lower.addWidget(activity_panel, 1)
        root.addLayout(lower, 1)
        root.addStretch(1)

    def _quick_button(self, text: str, section: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName("secondaryButton")
        button.setMinimumHeight(42)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda _checked=False, key=section: self.navigate_requested.emit(key))
        return button

    def set_recent_activity(self, events: list[dict]) -> None:
        if not events:
            self.activity_text.setText("Todavía no hay actividad registrada.")
            return
        lines = []
        for event in events:
            details = event.get("detalles") or {}
            label = details.get("nombre") or details.get("pokemon_nombre") or details.get("objeto_nombre") or details.get("movimiento_nombre")
            action = str(event.get("accion", "Actividad")).replace("AEquipo", " a equipo")
            timestamp = str(event.get("fecha_hora", ""))[:16].replace("T", " ")
            suffix = f" · {label}" if label else ""
            lines.append(f"{timestamp}  ·  {action}{suffix}")
        self.activity_text.setText("\n".join(lines))

    def filter_rows(self, _query: str) -> None:
        # La página de inicio no contiene una tabla que filtrar.
        return
