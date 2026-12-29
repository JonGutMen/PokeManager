"""Diálogos de captura para operaciones de PokéManager."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


def add_accept_cancel_buttons(
    dialog: QDialog,
    layout: QVBoxLayout,
    accept_handler,
    *,
    accept_text: str = "Aceptar",
) -> tuple[QPushButton, QPushButton]:
    """Añade botones visibles y de alto contraste a un diálogo.

    Se usan botones propios en lugar de etiquetas dependientes de la
    traducción del sistema o del estilo Qt.
    """
    row = QHBoxLayout()
    row.setContentsMargins(0, 12, 0, 0)
    row.setSpacing(10)
    row.addStretch(1)

    cancel_button = QPushButton("Cancelar", dialog)
    cancel_button.setObjectName("dialogCancelButton")
    cancel_button.setMinimumSize(112, 40)
    cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
    cancel_button.setStyleSheet(
        "QPushButton { background: #e8edf5; color: #24324a; "
        "border: 1px solid #c9d2e2; border-radius: 8px; padding: 8px 18px; "
        "font-weight: 650; } "
        "QPushButton:hover { background: #dce4f0; } "
        "QPushButton:pressed { background: #cfd9e8; }"
    )
    cancel_button.clicked.connect(dialog.reject)

    accept_button = QPushButton(accept_text, dialog)
    accept_button.setObjectName("dialogAcceptButton")
    accept_button.setMinimumSize(112, 40)
    accept_button.setCursor(Qt.CursorShape.PointingHandCursor)
    accept_button.setDefault(True)
    accept_button.setStyleSheet(
        "QPushButton { background: #4058a8; color: #ffffff; "
        "border: 1px solid #354b98; border-radius: 8px; padding: 8px 18px; "
        "font-weight: 700; } "
        "QPushButton:hover { background: #354b98; } "
        "QPushButton:pressed { background: #293d82; }"
    )
    accept_button.clicked.connect(accept_handler)

    row.addWidget(cancel_button)
    row.addWidget(accept_button)
    layout.addLayout(row)
    return accept_button, cancel_button


class ConfirmDeleteDialog(QDialog):
    """Diálogo de confirmación con botones explícitos y alto contraste."""

    def __init__(
        self,
        title: str,
        message: str,
        parent: QWidget | None = None,
        *,
        confirm_text: str = "Eliminar",
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(440)
        self.setSizeGripEnabled(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(20)

        message_label = QLabel(message, self)
        message_label.setWordWrap(True)
        message_label.setMinimumWidth(380)
        message_label.setStyleSheet(
            "QLabel { color: #20283a; background: transparent; font-size: 14px; }"
        )
        layout.addWidget(message_label)

        button_row = QHBoxLayout()
        button_row.addStretch(1)

        cancel_button = QPushButton("Cancelar", self)
        cancel_button.setObjectName("cancelDeleteButton")
        cancel_button.setMinimumSize(112, 42)
        cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_button.setStyleSheet(
            "QPushButton { background-color: #eef1fa; color: #26314b; "
            "border: 1px solid #cbd3e5; border-radius: 8px; padding: 9px 16px; "
            "font-weight: 650; } "
            "QPushButton:hover { background-color: #e0e6f5; } "
            "QPushButton:pressed { background-color: #d3dbef; }"
        )
        cancel_button.clicked.connect(self.reject)

        confirm_button = QPushButton(confirm_text, self)
        confirm_button.setObjectName("confirmDeleteButton")
        confirm_button.setMinimumSize(112, 42)
        confirm_button.setCursor(Qt.CursorShape.PointingHandCursor)
        confirm_button.setDefault(True)
        confirm_button.setStyleSheet(
            "QPushButton { background-color: #c62828; color: #ffffff; "
            "border: 1px solid #a91f1f; border-radius: 8px; padding: 9px 16px; "
            "font-weight: 700; } "
            "QPushButton:hover { background-color: #a91f1f; } "
            "QPushButton:pressed { background-color: #861919; }"
        )
        confirm_button.clicked.connect(self.accept)

        button_row.addWidget(cancel_button)
        button_row.addWidget(confirm_button)
        layout.addLayout(button_row)


def confirm_delete(
    parent: QWidget,
    title: str,
    message: str,
    *,
    confirm_text: str = "Eliminar",
) -> bool:
    """Muestra una confirmación y devuelve True solo al aceptar."""
    dialog = ConfirmDeleteDialog(title, message, parent, confirm_text=confirm_text)
    return dialog.exec() == QDialog.DialogCode.Accepted


class RecordDialog(QDialog):
    """Formulario sencillo para altas de una o varias cadenas de texto."""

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

        # Botones propios para que Aceptar/Cancelar sean visibles y coherentes
        # con el resto de diálogos de la aplicación.
        add_accept_cancel_buttons(
            self,
            root,
            self._validate_and_accept,
            accept_text="Aceptar",
        )

    def values(self) -> dict[str, str]:
        return {key: field.text().strip() for key, field in self.fields.items()}

    def _validate_and_accept(self) -> None:
        if self.fields and not next(iter(self.fields.values())).text().strip():
            QMessageBox.warning(self, "Campo obligatorio", "Introduce el nombre antes de continuar.")
            return
        self.accept()


class TeamDialog(QDialog):
    """Formulario para crear un equipo y asociarlo a un entrenador existente."""

    def __init__(self, trainers: list[dict], parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Nuevo equipo")
        self.setMinimumWidth(430)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Nombre del equipo")
        self.trainer_combo = QComboBox()
        for trainer in trainers:
            self.trainer_combo.addItem(f"{trainer['nombre']} (ID: {trainer['id']})", trainer["id"])

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Nombre", self.name_edit)
        form.addRow("Entrenador", self.trainer_combo)
        root.addLayout(form)
        add_accept_cancel_buttons(self, root, self._validate_and_accept)

    def values(self) -> tuple[str, int | None]:
        return self.name_edit.text().strip(), self.trainer_combo.currentData()

    def _validate_and_accept(self) -> None:
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Campo obligatorio", "Introduce el nombre del equipo.")
            return
        if self.trainer_combo.count() == 0:
            QMessageBox.warning(self, "Sin entrenadores", "Primero debes crear un entrenador.")
            return
        self.accept()


class AddPokemonDialog(QDialog):
    """Selecciona una especie existente y el nivel del Pokémon que se añadirá."""

    def __init__(self, species: list[dict], parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Añadir Pokémon al equipo")
        self.setMinimumWidth(430)
        self.species_combo = QComboBox()
        for item in species:
            self.species_combo.addItem(
                f"N.º {item['num_pokedex']:03d} · {item['nombre']} ({item['tipo1']})",
                item["num_pokedex"],
            )
        self.level_spin = QSpinBox()
        # La especificación del proyecto no define un máximo de nivel; no se impone aquí.
        self.level_spin.setRange(1, 2_147_483_647)
        self.level_spin.setValue(50)

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Especie", self.species_combo)
        form.addRow("Nivel", self.level_spin)
        root.addLayout(form)
        add_accept_cancel_buttons(self, root, self._validate_and_accept)

    def values(self) -> tuple[int | None, int]:
        return self.species_combo.currentData(), self.level_spin.value()

    def _validate_and_accept(self) -> None:
        if self.species_combo.count() == 0:
            QMessageBox.warning(self, "Pokédex vacía", "Primero debes importar especies a la Pokédex.")
            return
        self.accept()


class RemovePokemonDialog(QDialog):
    """Selecciona un Pokémon configurado que pertenece al equipo elegido."""

    def __init__(self, pokemon_list: list[dict], parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Retirar Pokémon del equipo")
        self.setMinimumWidth(430)
        self.pokemon_combo = QComboBox()
        for pokemon in pokemon_list:
            self.pokemon_combo.addItem(
                f"N.º {pokemon['num_pokedex']:03d} · {pokemon['nombre']} · Nivel {pokemon['nivel']} (ID: {pokemon['id']})",
                pokemon["id"],
            )

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Pokémon", self.pokemon_combo)
        root.addLayout(form)
        add_accept_cancel_buttons(self, root, self._validate_and_accept)

    def pokemon_id(self) -> int | None:
        return self.pokemon_combo.currentData()

    def _validate_and_accept(self) -> None:
        if self.pokemon_combo.count() == 0:
            QMessageBox.information(self, "Equipo vacío", "Este equipo no contiene Pokémon.")
            return
        self.accept()
