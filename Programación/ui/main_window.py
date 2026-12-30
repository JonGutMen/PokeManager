"""Ventana principal de PokéManager con gestión, roles locales y estadísticas (Fase 6)."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPlainTextEdit, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from PySide6 import QtSvg

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QPalette, QIcon

from controllers import (
    CatalogoController, EntrenadorController, EquipoController,
    EstadisticasController, PokemonController,
)
from database.connection import SessionLocal
from services import (
    ContextoSesion, PortapapelesEquipo, ServicioEstadisticas, ServicioRegistroActividad,
)
from ui.components import GlobalSearch, SidebarButton
from ui.dialogs import (
    AddPokemonDialog, RecordDialog, RemovePokemonDialog, TeamDialog, confirm_delete,
)
from ui.pages.catalog_page import CatalogPage
from ui.pages.dashboard_page import DashboardPage
from ui.pages.statistics_page import StatisticsPage
from ui.pokemon_config_dialog import PokemonConfigDialog, SelectPokemonDialog
from ui.filtcomp_dialogs import (
    ComparePokemonDialog, FilterPokemonDialog, FilteredPokemonResultsDialog, PasteTeamDialog,
)


class MainWindow(QMainWindow):
    def __init__(self, session_factory=SessionLocal, activity_path: str | Path | None = None):
        super().__init__()
        self.setWindowTitle("PokéManager")
        self.resize(1280, 820)
        self.setMinimumSize(1000, 680)

        self.session_context = ContextoSesion("Usuario")
        self.activity_service = ServicioRegistroActividad(activity_path)
        self.stats_service = ServicioEstadisticas(self.activity_service)
        self.portapapeles_equipo = PortapapelesEquipo()

        controller_options = {
            "session_context": self.session_context,
            "activity_service": self.activity_service,
        }
        self.entrenador_controller = EntrenadorController(session_factory, **controller_options)
        self.equipo_controller = EquipoController(
            session_factory, portapapeles_service=self.portapapeles_equipo, **controller_options
        )
        self.pokemon_controller = PokemonController(session_factory, **controller_options)
        self.catalogo_controller = CatalogoController(session_factory, **controller_options)
        self.estadisticas_controller = EstadisticasController(
            session_factory, self.stats_service, **controller_options
        )

        self._nav_buttons: dict[str, SidebarButton] = {}
        self._pages: dict[str, QWidget] = {}
        self._page_titles = {
            "dashboard": "Inicio", "trainers": "Entrenadores", "teams": "Equipos",
            "pokedex": "Pokédex", "objects": "Objetos", "moves": "Movimientos",
            "statistics": "Estadísticas",
        }

        root = QWidget()
        root.setObjectName("appRoot")
        self.setCentralWidget(root)
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(self._build_sidebar())

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(22, 18, 22, 12)
        content_layout.setSpacing(16)
        root_layout.addWidget(content, 1)
        content_layout.addWidget(self._build_topbar())
        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack, 1)

        self._build_pages()
        self.search.textChanged.connect(self._filter_current_page)
        self.role_combo.currentTextChanged.connect(self._change_role)
        self.navigate_to("dashboard")
        self._apply_role_permissions()
        self.refresh_data(show_errors=False)
        self.statusBar().showMessage("Datos conectados con SQLite. Registro de actividad local activado.")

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
        ruta_iconos = Path(__file__).resolve().parent / "assets"

        ruta_prueba = ruta_iconos / "entrenadores.svg"
        icono_prueba = QIcon(str(ruta_prueba))

        print("Ruta:", ruta_prueba)
        print("Existe el archivo:", ruta_prueba.is_file())
        print("Imagen vacía:", icono_prueba.pixmap(QSize(22, 22)).isNull())

        entries = [
            ("Inicio", "dashboard", "inicio.svg"),
            ("Entrenadores", "trainers", "entrenadores.svg"),
            ("Equipos", "teams", "equipos.svg"),
            ("Pokédex", "pokedex", "pokedex.svg"),
            ("Objetos", "objects", "objetos.svg"),
            ("Movimientos", "moves", "movimientos.svg"),
        ]

        for label, key, archivo_icono in entries:
            button = SidebarButton(label, key)

            button.setIcon(QIcon(str(ruta_iconos / archivo_icono)))
            button.setIconSize(QSize(22, 22))

            button.clicked.connect(
                lambda _checked=False, section=key: self.navigate_to(section)
            )

            self._nav_buttons[key] = button
            layout.addWidget(button)

        admin_label = QLabel("ADMINISTRACIÓN")
        admin_label.setObjectName("sidebarSection")
        layout.addWidget(admin_label)
        statistics_button = SidebarButton("Estadísticas", "statistics")
        statistics_button.setIcon(QIcon(str(ruta_iconos / "estadisticas.svg")))
        statistics_button.setIconSize(QSize(22, 22))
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
        role_label = QLabel("Rol local:")
        role_label.setStyleSheet("color: #68748a; font-weight: 650;")
        layout.addWidget(role_label)
        self.role_combo = QComboBox()
        self.role_combo.setObjectName("roleSelector")
        self.role_combo.addItems(["Usuario", "Administrador"])
        self.role_combo.setMinimumHeight(40)
        self.role_combo.setStyleSheet(
            "QComboBox#roleSelector {"
            " background: #ffffff; color: #20283a;"
            " border: 1px solid #d5dce8; border-radius: 9px;"
            " padding: 8px 34px 8px 12px; font-weight: 650;"
            " selection-background-color: #e8edff;"
            " selection-color: #263b7a;"
            "}"
            "QComboBox#roleSelector:hover { border: 1px solid #91a2d4; }"
            "QComboBox#roleSelector:focus { border: 1px solid #647bd0; }"
            "QComboBox#roleSelector::drop-down {"
            " subcontrol-origin: padding; subcontrol-position: top right;"
            " width: 28px; background: #f1f4fa;"
            " border-left: 1px solid #d5dce8;"
            " border-top-right-radius: 8px; border-bottom-right-radius: 8px;"
            "}"
            "QComboBox#roleSelector QAbstractItemView {"
            " background: #ffffff; color: #20283a;"
            " selection-background-color: #e8edff;"
            " selection-color: #263b7a;"
            " border: 1px solid #d5dce8; outline: 0;"
            " padding: 4px;"
            "}"
            "QComboBox#roleSelector QAbstractItemView::item {"
            " min-height: 30px; padding: 6px 10px;"
            "}"
            "QComboBox#roleSelector QAbstractItemView::item:hover {"
            " background: #f1f4fb; color: #20283a;"
            "}"
        )
        role_palette = self.role_combo.palette()
        role_palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
        role_palette.setColor(QPalette.ColorRole.Window, QColor("#ffffff"))
        role_palette.setColor(QPalette.ColorRole.Text, QColor("#20283a"))
        role_palette.setColor(QPalette.ColorRole.WindowText, QColor("#20283a"))
        role_palette.setColor(QPalette.ColorRole.Button, QColor("#f1f4fa"))
        role_palette.setColor(QPalette.ColorRole.ButtonText, QColor("#20283a"))
        role_palette.setColor(QPalette.ColorRole.Highlight, QColor("#e8edff"))
        role_palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#263b7a"))
        self.role_combo.setPalette(role_palette)
        self.role_combo.view().setPalette(role_palette)
        self.role_combo.view().setStyleSheet(
            "QListView { background: #ffffff; color: #20283a;"
            " selection-background-color: #e8edff;"
            " selection-color: #263b7a; border: 1px solid #d5dce8; }"
            "QListView::item { min-height: 30px; padding: 6px 10px; }"
            "QListView::item:hover { background: #f1f4fb; color: #20283a; }"
        )
        self.role_combo.setToolTip(
            "Selector de rol local para este prototipo. No es un sistema de autenticación ni protege frente a cambios de rol."
        )
        self.role_combo.setMinimumWidth(145)
        layout.addWidget(self.role_combo)
        return topbar

    def _build_pages(self) -> None:
        dashboard = DashboardPage()
        dashboard.navigate_requested.connect(self.navigate_to)
        self.dashboard_page = dashboard
        self._add_page("dashboard", dashboard)

        self.trainers_page = self._add_catalog_page(
            "trainers", "Entrenadores", "Crea entrenadores y consulta cuántos equipos tiene cada uno.",
            ["ID", "Nombre", "N.º de equipos"], "＋  Nuevo entrenador",
            "Aún no hay entrenadores", "Crea el primer entrenador para comenzar a organizar equipos.", "♟",
        )
        self.trainers_page.add_record_action("Eliminar seleccionado", "delete_trainer")
        self.trainers_page.add_record_action("Pegar equipo copiado", "paste_team")
        self.trainers_page.set_record_action_available("paste_team", False)
        self.trainers_page.record_action_requested.connect(self._trainer_record_action)

        self.teams_page = self._add_catalog_page(
            "teams", "Equipos", "Crea equipos para tus entrenadores. Cada equipo admite hasta seis Pokémon.",
            ["ID", "Equipo", "Entrenador", "N.º de Pokémon"], "＋  Nuevo equipo",
            "Aún no hay equipos", "Crea un equipo y asígnalo a uno de tus entrenadores.", "▦",
        )
        self.teams_page.add_record_action("Eliminar equipo", "delete_team")
        self.teams_page.add_record_action("Añadir Pokémon", "add_pokemon")
        self.teams_page.add_record_action("Retirar Pokémon", "remove_pokemon")
        self.teams_page.add_record_action("Configurar Pokémon", "configure_pokemon")
        self.teams_page.add_record_action("Copiar equipo", "copy_team")
        self.teams_page.add_record_action("Duplicar equipo", "duplicate_team")
        self.teams_page.record_action_requested.connect(self._team_record_action)

        self.pokedex_page = self._add_catalog_page(
            "pokedex", "Pokédex", "Busca especies y consulta sus tipos, generación y estadísticas base.",
            ["N.º Pokédex", "Nombre", "Tipo 1", "Tipo 2", "Generación", "HP", "Ataque", "Defensa", "At. Esp.", "Def. Esp.", "Velocidad"],
            "Importar catálogo", "La Pokédex está vacía", "Importa el catálogo local para mostrar las especies disponibles.", "⌕",
        )
        self.pokedex_page.set_info("Las especies se consultan directamente desde SQLite. Filtra ejemplares de equipos o compara estadísticas base.")
        self.pokedex_page.add_global_action("Filtrar Pokémon", "filter_pokemon")
        self.pokedex_page.add_global_action("Comparar Pokémon", "compare_pokemon")

        self.objects_page = self._add_catalog_page(
            "objects", "Objetos", "Administra el catálogo de objetos equipables. Haz doble clic en una fila para ver la descripción completa.",
            ["ID", "Nombre", "Categoría", "Descripción", "Efecto"], "＋  Nuevo objeto",
            "No hay objetos cargados", "Los objetos importados o creados aparecerán aquí.", "✧",
        )
        self.objects_page.configure_columns({0: 60, 1: 170, 2: 125, 3: 330, 4: 330})
        self.objects_page.add_record_action("Eliminar objeto", "delete_object")
        self.objects_page.record_action_requested.connect(self._catalog_record_action)
        self.objects_page.record_double_clicked.connect(
            lambda record_id: self._show_catalog_details("objects", record_id)
        )

        self.moves_page = self._add_catalog_page(
            "moves", "Movimientos", "Consulta las características y descripción de cada movimiento. Haz doble clic en una fila para ver todos los detalles.",
            ["ID", "Nombre", "Tipo", "Categoría", "Potencia", "Precisión", "PP", "Descripción"], "＋  Nuevo movimiento",
            "No hay movimientos cargados", "Los movimientos importados o creados aparecerán aquí.", "⚔",
        )
        self.moves_page.configure_columns({0: 55, 1: 155, 2: 100, 3: 105, 4: 80, 5: 90, 6: 55, 7: 370})
        self.moves_page.add_record_action("Eliminar movimiento", "delete_move")
        self.moves_page.record_action_requested.connect(self._catalog_record_action)
        self.moves_page.record_double_clicked.connect(
            lambda record_id: self._show_catalog_details("moves", record_id)
        )

        self.statistics_page = StatisticsPage()
        self.statistics_page.generate_requested.connect(self._generate_weekly_report)
        self._add_page("statistics", self.statistics_page)

    def _add_catalog_page(
        self, key: str, title: str, subtitle: str, columns: list[str], action_text: str | None,
        empty_title: str, empty_message: str, empty_symbol: str,
    ) -> CatalogPage:
        page = CatalogPage(
            section_key=key, title=title, subtitle=subtitle, columns=columns,
            action_text=action_text, empty_title=empty_title,
            empty_message=empty_message, empty_symbol=empty_symbol,
        )
        page.action_requested.connect(self._open_create_form)
        page.global_action_requested.connect(self._pokedex_global_action)
        self._add_page(key, page)
        return page

    def _add_page(self, key: str, page: QWidget) -> None:
        self._pages[key] = page
        self.stack.addWidget(page)

    def navigate_to(self, section: str) -> None:
        if section not in self._pages:
            return
        if section == "statistics" and not self.session_context.es_administrador:
            QMessageBox.information(
                self, "Acceso restringido",
                "Los informes semanales están reservados al Administrador. Cambia el rol local para acceder.",
            )
            return
        self.stack.setCurrentWidget(self._pages[section])
        for key, button in self._nav_buttons.items():
            button.setChecked(key == section)
        self.search.clear()
        self.search.setPlaceholderText(f"Buscar en {self._page_titles[section].lower()}...")
        self.statusBar().showMessage(f"Sección: {self._page_titles[section]}")

    def _change_role(self, role: str) -> None:
        try:
            self.session_context.cambiar_rol(role)
            self._apply_role_permissions()
            self.statusBar().showMessage(
                f"Rol local cambiado a {role}. Recuerda: este selector no sustituye a la autenticación.", 8000
            )
            if role != "Administrador" and self.stack.currentWidget() is self.statistics_page:
                self.navigate_to("dashboard")
        except ValueError as exc:
            self._show_error("Rol no válido", exc)

    def _apply_role_permissions(self) -> None:
        is_admin = self.session_context.es_administrador
        self._nav_buttons["statistics"].setEnabled(is_admin)
        self.objects_page.set_admin_controls_enabled(is_admin)
        self.moves_page.set_admin_controls_enabled(is_admin)
        self.statistics_page.set_access_allowed(is_admin)

    def _filter_current_page(self, query: str) -> None:
        page = self.stack.currentWidget()
        filter_method = getattr(page, "filter_rows", None)
        if callable(filter_method):
            filter_method(query)

    def refresh_data(self, *, show_errors: bool = True) -> None:
        """Recarga todos los catálogos y la actividad reciente desde fuentes locales."""
        try:
            trainers = self.entrenador_controller.listar_entrenadores()
            self.trainers_page.set_records([
                (item["id"], [item["id"], item["nombre"], item["numero_equipos"]])
                for item in trainers
            ])
            self.trainers_page.set_info(f"{len(trainers)} entrenador(es) registrados en SQLite.")

            teams = self.equipo_controller.listar_equipos()
            self.teams_page.set_records([
                (item["id"], [item["id"], item["nombre"], item["entrenador"], item["numero_pokemon"]])
                for item in teams
            ])
            self.teams_page.set_info(f"{len(teams)} equipo(s) registrados. Máximo de seis Pokémon por equipo.")

            species = self.pokemon_controller.listar_especies()
            self.pokedex_page.set_records([
                (item["num_pokedex"], [
                    item["num_pokedex"], item["nombre"], item["tipo1"], item["tipo2"],
                    item["generacion"], item["hp"], item["ataque"], item["defensa"],
                    item["ataque_especial"], item["defensa_especial"], item["velocidad"],
                ])
                for item in species
            ])
            self.pokedex_page.set_info(f"{len(species)} especie(s) disponibles en la Pokédex local.")

            objects = self.catalogo_controller.listar_objetos()
            self.objects_page.set_records([
                (item["id"], [item["id"], item["nombre"], item["categoria"], item["descripcion"], item["efecto"]])
                for item in objects
            ])
            self.objects_page.set_info(f"{len(objects)} objeto(s) en el catálogo local.")

            moves = self.catalogo_controller.listar_movimientos()
            self.moves_page.set_records([
                (item["id"], [item["id"], item["nombre"], item["tipo"], item["categoria"],
                              item["potencia"], item["precision"], item["pp"], item["descripcion"]])
                for item in moves
            ])
            self.moves_page.set_info(f"{len(moves)} movimiento(s) en el catálogo local.")
            self.dashboard_page.set_recent_activity(self.activity_service.ultimos_eventos(7))
            self._apply_role_permissions()
        except Exception as exc:
            if show_errors:
                self._show_error("No se pudieron cargar los datos", exc)
            else:
                self.statusBar().showMessage(f"No se pudieron cargar los datos: {exc}")

    def _open_create_form(self, section: str) -> None:
        if section == "trainers":
            dialog = RecordDialog("Nuevo entrenador", [("Nombre", "Nombre del entrenador")], self)
            if dialog.exec():
                try:
                    result = self.entrenador_controller.crear_entrenador(dialog.values()["Nombre"])
                    self.refresh_data()
                    self.statusBar().showMessage(f"Entrenador '{result['nombre']}' creado.", 6000)
                except Exception as exc:
                    self._show_error("No se pudo crear el entrenador", exc)
            return
        if section == "teams":
            self._create_team()
            return
        if section == "objects":
            dialog = RecordDialog("Nuevo objeto", [
                ("Nombre", "Nombre del objeto"), ("Categoría", "Categoría"),
                ("Descripción", "Descripción breve"), ("Efecto", "Efecto del objeto"),
            ], self)
            if dialog.exec():
                values = dialog.values()
                try:
                    result = self.catalogo_controller.crear_objeto(
                        values["Nombre"], values["Categoría"], values["Descripción"], values["Efecto"]
                    )
                    self.refresh_data()
                    self.statusBar().showMessage(f"Objeto '{result['nombre']}' añadido al catálogo.", 6000)
                except Exception as exc:
                    self._show_error("No se pudo añadir el objeto", exc)
            return
        if section == "moves":
            dialog = RecordDialog("Nuevo movimiento", [
                ("Nombre", "Nombre del movimiento"), ("Tipo", "Tipo elemental"),
                ("Categoría", "Físico, especial o estado"), ("Potencia", "Opcional"),
                ("Precisión", "0-100; opcional"), ("PP", "Opcional"),
                ("Descripción", "Descripción o efecto"),
            ], self)
            if dialog.exec():
                values = dialog.values()
                try:
                    result = self.catalogo_controller.crear_movimiento(
                        values["Nombre"], values["Tipo"], values["Categoría"],
                        values["Potencia"], values["Precisión"], values["PP"], values["Descripción"],
                    )
                    self.refresh_data()
                    self.statusBar().showMessage(f"Movimiento '{result['nombre']}' añadido al catálogo.", 6000)
                except Exception as exc:
                    self._show_error("No se pudo añadir el movimiento", exc)
            return
        if section == "pokedex":
            if not self.session_context.es_administrador:
                QMessageBox.information(self, "Acceso restringido", "La importación del catálogo está reservada al Administrador.")
                return
            path, _selected_filter = QFileDialog.getOpenFileName(
                self, "Seleccionar catálogo de especies", "", "Catálogos (*.csv *.json)"
            )
            if not path:
                return
            try:
                result = self.catalogo_controller.importar_especies(path)
                self.refresh_data()
                QMessageBox.information(
                    self, "Catálogo importado",
                    f"Especies creadas: {result['creadas']}\nEspecies actualizadas: {result['actualizadas']}\n"
                    f"Total procesado: {result['total']}\n\n"
                    "La tabla de compatibilidad de movimientos se importa por separado.",
                )
            except Exception as exc:
                self._show_error("No se pudo importar el catálogo", exc)

    def _create_team(self) -> None:
        try:
            trainers = self.entrenador_controller.listar_entrenadores()
            if not trainers:
                QMessageBox.information(self, "Primero crea un entrenador", "Para crear un equipo necesitas tener al menos un entrenador.")
                return
            dialog = TeamDialog(trainers, self)
            if dialog.exec():
                name, trainer_id = dialog.values()
                result = self.equipo_controller.crear_equipo(name, trainer_id)
                self.refresh_data()
                self.statusBar().showMessage(f"Equipo '{result['nombre']}' creado para {result['entrenador']}.", 6000)
        except Exception as exc:
            self._show_error("No se pudo crear el equipo", exc)

    def _trainer_record_action(self, action: str, trainer_id: int) -> None:
        if action == "paste_team":
            self._paste_team(trainer_id)
            return
        if action != "delete_trainer":
            return
        row_name = self._selected_cell_text(self.trainers_page, 1)
        confirmed = confirm_delete(
            self, "Eliminar entrenador",
            f"¿Seguro que quieres eliminar a '{row_name}'? También se eliminarán sus equipos y los Pokémon configurados en ellos.",
        )
        if not confirmed:
            return
        try:
            name = self.entrenador_controller.eliminar_entrenador(trainer_id)
            self.refresh_data()
            self.statusBar().showMessage(f"Entrenador '{name}' eliminado.", 6000)
        except Exception as exc:
            self._show_error("No se pudo eliminar el entrenador", exc)

    def _team_record_action(self, action: str, team_id: int) -> None:
        if action == "delete_team":
            self._delete_team(team_id)
        elif action == "add_pokemon":
            self._add_pokemon(team_id)
        elif action == "remove_pokemon":
            self._remove_pokemon(team_id)
        elif action == "configure_pokemon":
            self._configure_pokemon(team_id)
        elif action == "copy_team":
            self._copy_team(team_id)
        elif action == "duplicate_team":
            self._duplicate_team(team_id)

    def _copy_team(self, team_id: int) -> None:
        try:
            summary = self.equipo_controller.copiar_equipo(team_id)
            self.trainers_page.set_record_action_available("paste_team", True)
            self.statusBar().showMessage(
                f"Equipo '{summary['nombre']}' copiado: {summary['numero_pokemon']} Pokémon. "
                "Selecciona un entrenador y pulsa 'Pegar equipo copiado'.", 9000
            )
        except Exception as exc:
            self._show_error("No se pudo copiar el equipo", exc)

    def _paste_team(self, entrenador_id: int) -> None:
        summary = self.portapapeles_equipo.resumen()
        if summary is None:
            QMessageBox.information(self, "Portapapeles vacío", "Copia primero un equipo.")
            self.trainers_page.set_record_action_available("paste_team", False)
            return
        trainer_name = self._selected_cell_text(self.trainers_page, 1)
        dialog = PasteTeamDialog(summary["nombre"], trainer_name, self)
        if not dialog.exec():
            return
        try:
            result = self.equipo_controller.pegar_equipo(dialog.team_name(), entrenador_id)
            self.refresh_data()
            self.statusBar().showMessage(
                f"Equipo '{result['nombre']}' pegado para {result['entrenador']} "
                f"con {result['numero_pokemon']} Pokémon.", 8000
            )
        except Exception as exc:
            self._show_error("No se pudo pegar el equipo", exc)

    def _duplicate_team(self, team_id: int) -> None:
        try:
            result = self.equipo_controller.duplicar_equipo(team_id)
            self.refresh_data()
            self.statusBar().showMessage(
                f"Equipo duplicado como '{result['nombre']}' para {result['entrenador']}. "
                f"Se han copiado {result['numero_pokemon']} Pokémon.", 8000
            )
        except Exception as exc:
            self._show_error("No se pudo duplicar el equipo", exc)

    def _pokedex_global_action(self, action: str) -> None:
        if action == "filter_pokemon":
            self._filter_configured_pokemon()
        elif action == "compare_pokemon":
            self._compare_pokemon()

    def _filter_configured_pokemon(self) -> None:
        try:
            species = self.pokemon_controller.listar_especies()
            dialog = FilterPokemonDialog(
                species,
                max_level=getattr(self.pokemon_controller.reglas, "nivel_maximo", 100),
                parent=self,
            )
            if not dialog.exec():
                return
            results = self.pokemon_controller.filtrar_pokemon_configurados(**dialog.filters())
            result_dialog = FilteredPokemonResultsDialog(results, self)
            result_dialog.exec()
            self.statusBar().showMessage(f"Filtro aplicado: {len(results)} Pokémon encontrado(s).", 6000)
        except Exception as exc:
            self._show_error("No se pudieron filtrar los Pokémon", exc)

    def _compare_pokemon(self) -> None:
        try:
            species = self.pokemon_controller.listar_especies()
            if len(species) < 2:
                QMessageBox.information(
                    self, "Pokédex insuficiente", "Necesitas al menos dos especies en la Pokédex para compararlas."
                )
                return
            dialog = ComparePokemonDialog(species, self.pokemon_controller.comparar_especies, self)
            dialog.exec()
        except Exception as exc:
            self._show_error("No se pudieron comparar los Pokémon", exc)

    def _configure_pokemon(self, team_id: int) -> None:
        try:
            pokemon_list = self.pokemon_controller.listar_pokemon_equipo(team_id)
            if not pokemon_list:
                QMessageBox.information(self, "Equipo vacío", "Añade primero un Pokémon al equipo para poder configurarlo.")
                return
            selector = SelectPokemonDialog(pokemon_list, self)
            if not selector.exec():
                return
            pokemon_id = selector.pokemon_id()
            if pokemon_id is None:
                return
            details = self.pokemon_controller.obtener_configuracion(pokemon_id)
            objects = self.pokemon_controller.listar_objetos()
            compatible_moves = self.pokemon_controller.listar_movimientos_compatibles(pokemon_id)
            dialog = PokemonConfigDialog(details, objects, compatible_moves, self, rules=self.pokemon_controller.reglas)
            if not dialog.exec():
                return
            updated = self.pokemon_controller.guardar_configuracion(pokemon_id, dialog.values())
            self.refresh_data()
            final_stats = updated["estadisticas_finales"]
            self.statusBar().showMessage(
                f"Configuración de {updated['nombre']} guardada. PS {final_stats['hp']} · "
                f"Atq. {final_stats['ataque']} · Def. {final_stats['defensa']} · Vel. {final_stats['velocidad']}", 9000,
            )
        except Exception as exc:
            self._show_error("No se pudo guardar la configuración", exc)

    def _delete_team(self, team_id: int) -> None:
        team_name = self._selected_cell_text(self.teams_page, 1)
        confirmed = confirm_delete(self, "Eliminar equipo", f"¿Seguro que quieres eliminar el equipo '{team_name}' y sus Pokémon configurados?")
        if not confirmed:
            return
        try:
            name = self.equipo_controller.eliminar_equipo(team_id)
            self.refresh_data()
            self.statusBar().showMessage(f"Equipo '{name}' eliminado.", 6000)
        except Exception as exc:
            self._show_error("No se pudo eliminar el equipo", exc)

    def _add_pokemon(self, team_id: int) -> None:
        try:
            species = self.pokemon_controller.listar_especies()
            if not species:
                QMessageBox.information(self, "Pokédex vacía", "Importa primero el catálogo CSV/JSON para poder añadir Pokémon.")
                return
            dialog = AddPokemonDialog(species, self)
            if dialog.exec():
                num_pokedex, level = dialog.values()
                result = self.pokemon_controller.anadir_pokemon(team_id, num_pokedex, level)
                self.refresh_data()
                self.statusBar().showMessage(f"{result['nombre']} añadido al equipo.", 6000)
        except Exception as exc:
            self._show_error("No se pudo añadir el Pokémon", exc)

    def _remove_pokemon(self, team_id: int) -> None:
        try:
            pokemon_list = self.pokemon_controller.listar_pokemon_equipo(team_id)
            if not pokemon_list:
                QMessageBox.information(self, "Equipo vacío", "El equipo seleccionado no contiene Pokémon.")
                return
            dialog = RemovePokemonDialog(pokemon_list, self)
            if dialog.exec():
                name = self.pokemon_controller.quitar_pokemon(team_id, dialog.pokemon_id())
                self.refresh_data()
                self.statusBar().showMessage(f"{name} retirado del equipo.", 6000)
        except Exception as exc:
            self._show_error("No se pudo retirar el Pokémon", exc)

    def _show_catalog_details(self, section: str, record_id: int) -> None:
        """Muestra descripciones extensas en un diálogo legible al hacer doble clic."""
        if section == "objects":
            records = self.catalogo_controller.listar_objetos()
            fields = (("Categoría", "categoria"), ("Descripción", "descripcion"), ("Efecto", "efecto"))
            title_prefix = "Objeto"
        elif section == "moves":
            records = self.catalogo_controller.listar_movimientos()
            fields = (
                ("Tipo", "tipo"), ("Categoría", "categoria"), ("Potencia", "potencia"),
                ("Precisión", "precision"), ("PP", "pp"), ("Descripción", "descripcion"),
            )
            title_prefix = "Movimiento"
        else:
            return

        record = next((item for item in records if item["id"] == record_id), None)
        if record is None:
            self._show_error("Registro no encontrado", RuntimeError("El registro ya no existe en el catálogo."))
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"{title_prefix}: {record['nombre']}")
        dialog.setMinimumSize(560, 420)
        dialog.resize(680, 540)
        layout = QVBoxLayout(dialog)
        heading = QLabel(record["nombre"])
        heading.setStyleSheet("font-size: 19px; font-weight: 700; color: #20283a; padding: 4px 0;")
        layout.addWidget(heading)

        for label, key in fields:
            value = record.get(key)
            if value is None or value == "":
                continue
            field_label = QLabel(label)
            field_label.setStyleSheet("font-weight: 650; color: #35415a; padding-top: 5px;")
            layout.addWidget(field_label)
            text = QPlainTextEdit()
            text.setReadOnly(True)
            text.setStyleSheet(
                "QPlainTextEdit { background: #ffffff; color: #20283a; "
                "border: 1px solid #d5dce8; border-radius: 7px; padding: 6px; }"
            )
            text.setPlainText(str(value))
            text.setMinimumHeight(42)
            text.setMaximumHeight(125 if key in {"descripcion", "efecto"} else 55)
            layout.addWidget(text)

        close_button = QPushButton("Cerrar")
        close_button.setObjectName("primaryButton")
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button, 0, Qt.AlignmentFlag.AlignRight)
        dialog.exec()

    def _catalog_record_action(self, action: str, record_id: int) -> None:
        if action == "delete_object":
            page = self.objects_page
            title, kind = "Eliminar objeto", "objeto"
            controller_call = self.catalogo_controller.eliminar_objeto
        elif action == "delete_move":
            page = self.moves_page
            title, kind = "Eliminar movimiento", "movimiento"
            controller_call = self.catalogo_controller.eliminar_movimiento
        else:
            return
        name = self._selected_cell_text(page, 1)
        if not confirm_delete(
            self,
            title,
            f"¿Seguro que quieres eliminar {kind} '{name}'? Esta operación puede afectar a las configuraciones que lo utilizan.",
            confirm_text="Aceptar",
        ):
            return
        try:
            removed = controller_call(record_id)
            self.refresh_data()
            self.statusBar().showMessage(f"{kind.capitalize()} '{removed}' eliminado del catálogo.", 6000)
        except Exception as exc:
            self._show_error(f"No se pudo eliminar el {kind}", exc)

    def _generate_weekly_report(self) -> None:
        try:
            report = self.estadisticas_controller.generar_informe_semanal()
            self.statistics_page.set_report(report)
            self.dashboard_page.set_recent_activity(self.activity_service.ultimos_eventos(7))
            self.statusBar().showMessage(
                f"Informe generado: {report['total_eventos']} evento(s) en los últimos siete días.", 7000
            )
        except Exception as exc:
            self._show_error("No se pudo generar el informe semanal", exc)

    @staticmethod
    def _selected_cell_text(page: CatalogPage, column: int) -> str:
        row = page.table.currentRow()
        item = page.table.item(row, column) if row >= 0 else None
        return item.text() if item is not None else "registro seleccionado"

    def _show_error(self, title: str, error: Exception) -> None:
        QMessageBox.warning(self, title, str(error))
        self.statusBar().showMessage(f"Error: {error}", 8000)
