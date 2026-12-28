"""Ventana principal y navegación de PokéManager."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ui.components import GlobalSearch, SidebarButton
from ui.dialogs import RecordDialog
from ui.pages.catalog_page import CatalogPage
from ui.pages.dashboard_page import DashboardPage


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PokéManager")
        self.resize(1280, 820)
        self.setMinimumSize(1000, 680)

        self._nav_buttons: dict[str, SidebarButton] = {}
        self._pages: dict[str, QWidget] = {}
        self._page_titles = {
            "dashboard": "Inicio",
            "trainers": "Entrenadores",
            "teams": "Equipos",
            "pokedex": "Pokédex",
            "objects": "Objetos",
            "moves": "Movimientos",
            "statistics": "Estadísticas",
        }

        root = QWidget()
        root.setObjectName("appRoot")
        self.setCentralWidget(root)
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.sidebar = self._build_sidebar()
        root_layout.addWidget(self.sidebar)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(22, 18, 22, 12)
        content_layout.setSpacing(16)
        root_layout.addWidget(content, 1)

        topbar = self._build_topbar()
        content_layout.addWidget(topbar)

        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack, 1)

        self._build_pages()
        self.search.textChanged.connect(self._filter_current_page)
        self.statusBar().showMessage(
            "Interfaz de Fase 3: navegación preparada. La conexión de datos se incorporará en la Fase 4."
        )
        self.navigate_to("dashboard")

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(226)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(15, 22, 15, 16)
        layout.setSpacing(7)

        brand = QVBoxLayout()
        brand.setContentsMargins(10, 0, 8, 20)
        brand.setSpacing(4)
        title = QLabel("◆  PokéManager")
        title.setObjectName("brandTitle")
        subtitle = QLabel("TEAM & POKÉDEX MANAGER")
        subtitle.setObjectName("brandSubtitle")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        layout.addLayout(brand)

        section_label = QLabel("ESPACIO DE TRABAJO")
        section_label.setObjectName("sidebarSection")
        layout.addWidget(section_label)

        entries = [
            ("⌂   Inicio", "dashboard"),
            ("♟   Entrenadores", "trainers"),
            ("▦   Equipos", "teams"),
            ("⌕   Pokédex", "pokedex"),
            ("✧   Objetos", "objects"),
            ("⚔   Movimientos", "moves"),
        ]
        for label, key in entries:
            button = SidebarButton(label, key)
            button.clicked.connect(lambda _checked=False, section=key: self.navigate_to(section))
            self._nav_buttons[key] = button
            layout.addWidget(button)

        admin_label = QLabel("ADMINISTRACIÓN")
        admin_label.setObjectName("sidebarSection")
        layout.addWidget(admin_label)
        statistics_button = SidebarButton("▤   Estadísticas", "statistics")
        statistics_button.clicked.connect(lambda: self.navigate_to("statistics"))
        self._nav_buttons["statistics"] = statistics_button
        layout.addWidget(statistics_button)
        layout.addStretch(1)

        footer = QLabel("Aplicación local\nWindows 10 / Windows 11")
        footer.setObjectName("sidebarFooter")
        footer.setContentsMargins(10, 12, 8, 4)
        layout.addWidget(footer)
        return sidebar

    def _build_topbar(self) -> QFrame:
        topbar = QFrame()
        topbar.setObjectName("topbar")
        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(17, 11, 17, 11)
        layout.setSpacing(12)

        section_label = QLabel("POKÉMANAGER")
        section_label.setStyleSheet("font-weight: 800; color: #7a8498; letter-spacing: 1px;")
        layout.addWidget(section_label)
        layout.addStretch(1)

        self.search = GlobalSearch()
        layout.addWidget(self.search)

        profile = QPushButton("●  Usuario local")
        profile.setObjectName("secondaryButton")
        profile.setEnabled(False)
        layout.addWidget(profile)
        return topbar

    def _build_pages(self) -> None:
        dashboard = DashboardPage()
        dashboard.navigate_requested.connect(self.navigate_to)
        self._add_page("dashboard", dashboard)

        self._add_catalog_page(
            "trainers", "Entrenadores",
            "Crea y organiza los entrenadores y consulta los equipos asociados.",
            ["ID", "Nombre", "N.º de equipos"], "＋  Nuevo entrenador",
            "Aún no hay entrenadores", "Cuando conectemos el repositorio, aquí aparecerán los entrenadores guardados.", "♟",
        )
        self._add_catalog_page(
            "teams", "Equipos",
            "Administra las formaciones de cada entrenador. Cada equipo admite hasta seis Pokémon.",
            ["ID", "Equipo", "Entrenador", "Pokémon"], "＋  Nuevo equipo",
            "Aún no hay equipos", "Los equipos y sus Pokémon aparecerán aquí al conectar la base de datos.", "▦",
        )
        self._add_catalog_page(
            "pokedex", "Pokédex",
            "Busca especies y consulta sus tipos, generación y estadísticas base.",
            ["N.º", "Nombre", "Tipo 1", "Tipo 2", "Generación", "HP", "Ataque", "Defensa", "At. Esp.", "Def. Esp.", "Velocidad"],
            "Importar catálogo", "La Pokédex está preparada", "Importa el catálogo local para mostrar aquí las especies disponibles.", "⌕",
        )
        self._add_catalog_page(
            "objects", "Objetos",
            "Consulta el catálogo de objetos que pueden equiparse a los Pokémon.",
            ["ID", "Nombre", "Categoría", "Descripción"], "＋  Nuevo objeto",
            "No hay objetos cargados", "Los objetos se mostrarán aquí una vez incorporado el catálogo.", "✧",
        )
        self._add_catalog_page(
            "moves", "Movimientos",
            "Consulta los movimientos y sus características, y su compatibilidad con cada especie.",
            ["ID", "Nombre", "Tipo", "Categoría", "Potencia", "Precisión", "PP"], "＋  Nuevo movimiento",
            "No hay movimientos cargados", "Los movimientos se mostrarán aquí una vez incorporado el catálogo.", "⚔",
        )
        self._add_catalog_page(
            "statistics", "Estadísticas de uso",
            "Informes semanales de Pokémon, objetos y movimientos para el administrador.",
            ["Periodo", "Pokémon más usado", "Objeto más usado", "Movimiento más usado"], None,
            "Todavía no hay informes", "Los informes se generarán cuando se implemente el registro de actividad y el módulo de estadísticas.", "▤",
        )

    def _add_catalog_page(
        self, key: str, title: str, subtitle: str, columns: list[str], action_text: str | None,
        empty_title: str, empty_message: str, empty_symbol: str,
    ) -> None:
        page = CatalogPage(
            section_key=key,
            title=title,
            subtitle=subtitle,
            columns=columns,
            action_text=action_text,
            empty_title=empty_title,
            empty_message=empty_message,
            empty_symbol=empty_symbol,
        )
        page.action_requested.connect(self._open_visual_form)
        self._add_page(key, page)

    def _add_page(self, key: str, page: QWidget) -> None:
        self._pages[key] = page
        self.stack.addWidget(page)

    def navigate_to(self, section: str) -> None:
        if section not in self._pages:
            return
        self.stack.setCurrentWidget(self._pages[section])
        for key, button in self._nav_buttons.items():
            button.setChecked(key == section)
        self.search.clear()
        self.search.setPlaceholderText(f"Buscar en {self._page_titles[section].lower()}...")
        self.statusBar().showMessage(f"Sección: {self._page_titles[section]}")

    def _filter_current_page(self, query: str) -> None:
        page = self.stack.currentWidget()
        filter_method = getattr(page, "filter_rows", None)
        if callable(filter_method):
            filter_method(query)

    def _open_visual_form(self, section: str) -> None:
        """Abre formularios de interfaz; aún no persiste registros en esta fase."""
        definitions = {
            "trainers": ("Nuevo entrenador", [("Nombre", "Nombre del entrenador")]),
            "teams": ("Nuevo equipo", [("Nombre", "Nombre del equipo"), ("Entrenador", "Nombre del entrenador asociado")]),
            "objects": ("Nuevo objeto", [("Nombre", "Nombre del objeto"), ("Categoría", "Categoría"), ("Descripción", "Descripción breve")]),
            "moves": ("Nuevo movimiento", [("Nombre", "Nombre del movimiento"), ("Tipo", "Tipo elemental"), ("Categoría", "Físico, especial o estado")]),
            "pokedex": ("Importar catálogo", [("Archivo", "Ruta del catálogo CSV o JSON")]),
        }
        if section not in definitions:
            return
        title, fields = definitions[section]
        dialog = RecordDialog(title, fields, self)
        if dialog.exec():
            QMessageBox.information(
                self,
                "Interfaz preparada",
                "El formulario funciona visualmente, pero todavía no guarda datos. "
                "La conexión con los repositorios y controladores se implementará en la Fase 4."
            )
            self.statusBar().showMessage("Formulario completado; guardado pendiente de la Fase 4.", 6000)
