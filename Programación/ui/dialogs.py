"""Diálogos de captura visual. La persistencia se conectará en la fase 4."""

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)


class RecordDialog(QDialog):
    """Formulario genérico para preparar altas sin guardar todavía en SQLite."""

    def __init__(self, title: str, fields: list[tuple[str, str]], parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(410)
        self.fields: dict[str, QLineEdit] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(16)

        form = QFormLayout()
        form.setVerticalSpacing(12)
        form.setHorizontalSpacing(16)
        for key, placeholder in fields:
            edit = QLineEdit()
            edit.setObjectName("formInput")
            edit.setPlaceholderText(placeholder)
            self.fields[key] = edit
            form.addRow(key, edit)
        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def values(self) -> dict[str, str]:
        return {key: field.text().strip() for key, field in self.fields.items()}

    def _validate_and_accept(self) -> None:
        if self.fields:
            first_value = next(iter(self.fields.values())).text().strip()
            if not first_value:
                QMessageBox.warning(self, "Campo obligatorio", "Introduce el nombre antes de continuar.")
                return
        self.accept()
