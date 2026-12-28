"""Componentes reutilizables de la interfaz."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class SidebarButton(QPushButton):
    """Botón de navegación con estado seleccionado."""

    def __init__(self, label: str, section: str, parent: QWidget | None = None):
        super().__init__(label, parent)
        self.section = section
        self.setObjectName("navButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(42)


class StatCard(QFrame):
    def __init__(self, title: str, value: str, caption: str, accent: str = "#536bc0"):
        super().__init__()
        self.setObjectName("statCard")
        self.setMinimumHeight(118)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(17, 15, 17, 14)
        layout.setSpacing(6)

        title_label = QLabel(title)
        title_label.setStyleSheet("color: #758097; font-weight: 650;")
        value_label = QLabel(value)
        value_label.setObjectName("statValue")
        value_label.setStyleSheet(f"color: {accent};")
        caption_label = QLabel(caption)
        caption_label.setObjectName("statCaption")
        caption_label.setWordWrap(True)

        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addWidget(caption_label)


class PageHeader(QWidget):
    action_clicked = Signal()

    def __init__(self, title: str, subtitle: str, action_text: str | None = None):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 8)
        layout.setSpacing(12)

        text_column = QVBoxLayout()
        text_column.setSpacing(4)
        title_label = QLabel(title)
        title_label.setObjectName("pageTitle")
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("pageSubtitle")
        subtitle_label.setWordWrap(True)
        text_column.addWidget(title_label)
        text_column.addWidget(subtitle_label)
        layout.addLayout(text_column, 1)

        if action_text:
            self.action_button = QPushButton(action_text)
            self.action_button.setObjectName("primaryButton")
            self.action_button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.action_button.clicked.connect(self.action_clicked.emit)
            layout.addWidget(self.action_button, 0, Qt.AlignmentFlag.AlignVCenter)
        else:
            self.action_button = None


class EmptyState(QFrame):
    def __init__(self, title: str, message: str, symbol: str = "◇"):
        super().__init__()
        self.setObjectName("panel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 25, 20, 25)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon = QLabel(symbol)
        icon.setObjectName("emptyIcon")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading = QLabel(title)
        heading.setObjectName("emptyTitle")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        detail = QLabel(message)
        detail.setObjectName("emptyText")
        detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        detail.setWordWrap(True)

        layout.addWidget(icon)
        layout.addWidget(heading)
        layout.addWidget(detail)


class GlobalSearch(QLineEdit):
    """Campo de búsqueda global; filtra las filas de la sección visible."""

    def __init__(self):
        super().__init__()
        self.setObjectName("globalSearch")
        self.setPlaceholderText("Buscar en la sección actual...")
        self.setClearButtonEnabled(True)
        self.setMinimumWidth(250)
        self.setMaximumWidth(380)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
