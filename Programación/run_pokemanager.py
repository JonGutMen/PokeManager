"""Punto de entrada gráfico de PokéManager."""

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from database import init_db
from ui.main_window import MainWindow
from ui.styles import APP_STYLESHEET


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("PokéManager")
    app.setOrganizationName("Grupo 19")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    try:
        # Inicializa las tablas si todavía no existen; no elimina datos existentes.
        init_db()
    except Exception as exc:
        QMessageBox.critical(
            None,
            "Error al inicializar la base de datos",
            "No se pudo preparar la base de datos de PokéManager.\n\n"
            f"Detalle: {exc}",
        )
        return 1

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
