"""Ventana principal conectada a repositorios y controladores (Fase 4)."""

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

from controllers import EntrenadorController, EquipoController, PokemonController
from database.connection import SessionLocal
from ui.components import GlobalSearch, SidebarButton
from ui.dialogs import (
    AddPokemonDialog, RecordDialog, RemovePokemonDialog, TeamDialog, confirm_delete,
)
from ui.pages.catalog_page import CatalogPage
from ui.pages.dashboard_page import DashboardPage
from ui.pokemon_config_dialog import PokemonConfigDialog, SelectPokemonDialog


class MainWindow(QMainWindow):
    def __init__(self, session_factory=SessionLocal):
        super().__init__()
        self.setWindowTitle("PokéManager")
        self.resize(1280, 820)
        self.setMinimumSize(1000, 680)

        self.entrenador_controller = EntrenadorController(session_factory)
        self.equipo_controller = EquipoController(session_factory)
        self.pokemon_controller = PokemonController(session_factory)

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
        self.navigate_to("dashboard")
        self.refresh_data(show_errors=False)
        self.statusBar().showMessage("Datos conectados con SQLite.")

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

        self.trainers_page = self._add_catalog_page(
            "trainers", "Entrenadores",
            "Crea entrenadores y consulta cuántos equipos tiene cada uno.",
            ["ID", "Nombre", "N.º de equipos"], "＋  Nuevo entrenador",
            "Aún no hay entrenadores", "Crea el primer entrenador para comenzar a organizar equipos.", "♟",
        )
        self.trainers_page.add_record_action("Eliminar seleccionado", "delete_trainer")
        self.trainers_page.record_action_requested.connect(self._trainer_record_action)

        self.teams_page = self._add_catalog_page(
            "teams", "Equipos",
            "Crea equipos para tus entrenadores. Cada equipo admite hasta seis Pokémon.",
            ["ID", "Equipo", "Entrenador", "N.º de Pokémon"], "＋  Nuevo equipo",
            "Aún no hay equipos", "Crea un equipo y asígnalo a uno de tus entrenadores.", "▦",
        )
        self.teams_page.add_record_action("Eliminar equipo", "delete_team")
        self.teams_page.add_record_action("Añadir Pokémon", "add_pokemon")
        self.teams_page.add_record_action("Retirar Pokémon", "remove_pokemon")
        self.teams_page.add_record_action("Configurar Pokémon", "configure_pokemon")
        self.teams_page.record_action_requested.connect(self._team_record_action)

        self.pokedex_page = self._add_catalog_page(
            "pokedex", "Pokédex",
            "Busca especies y consulta sus tipos, generación y estadísticas base.",
            ["N.º Pokédex", "Nombre", "Tipo 1", "Tipo 2", "Generación", "HP", "Ataque", "Defensa", "At. Esp.", "Def. Esp.", "Velocidad"],
            "Importar catálogo", "La Pokédex está vacía", "Importa el catálogo local para mostrar las especies disponibles.", "⌕",
        )
        self.pokedex_page.set_info("Las especies se consultan directamente desde SQLite.")

        self._add_catalog_page(
            "objects", "Objetos", "Consulta el catálogo de objetos que pueden equiparse a los Pokémon.",
            ["ID", "Nombre", "Categoría", "Descripción"], "＋  Nuevo objeto",
            "No hay objetos cargados", "La gestión del catálogo de objetos se conectará en una fase posterior.", "✧",
        )
        self._add_catalog_page(
            "moves", "Movimientos", "Consulta los movimientos y sus características y compatibilidades.",
            ["ID", "Nombre", "Tipo", "Categoría", "Potencia", "Precisión", "PP"], "＋  Nuevo movimiento",
            "No hay movimientos cargados", "La gestión del catálogo de movimientos se conectará en una fase posterior.", "⚔",
        )
        self._add_catalog_page(
            "statistics", "Estadísticas de uso", "Informes semanales de Pokémon, objetos y movimientos para el administrador.",
            ["Periodo", "Pokémon más usado", "Objeto más usado", "Movimiento más usado"], None,
            "Todavía no hay informes", "Los informes se implementarán junto al registro de actividad.", "▤",
        )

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
        self._add_page(key, page)
        return page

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

    def refresh_data(self, *, show_errors: bool = True) -> None:
        """Recarga entrenadores, equipos y especies desde los controladores."""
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

        definitions = {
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
                self, "Funcionalidad pendiente",
                "Este formulario todavía no persiste datos. La conexión de catálogos se abordará en una fase posterior.",
            )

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
        if action != "delete_trainer":
            return
        row_name = self._selected_cell_text(self.trainers_page, 1)
        confirmed = confirm_delete(
            self,
            "Eliminar entrenador",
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


    def _configure_pokemon(self, team_id: int) -> None:
        """Abre el selector y el editor de configuración del Pokémon elegido."""
        try:
            pokemon_list = self.pokemon_controller.listar_pokemon_equipo(team_id)
            if not pokemon_list:
                QMessageBox.information(
                    self, "Equipo vacío",
                    "Añade primero un Pokémon al equipo para poder configurarlo.",
                )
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
            dialog = PokemonConfigDialog(
                details, objects, compatible_moves, self, rules=self.pokemon_controller.reglas
            )
            if not dialog.exec():
                return

            updated = self.pokemon_controller.guardar_configuracion(pokemon_id, dialog.values())
            self.refresh_data()
            final_stats = updated["estadisticas_finales"]
            self.statusBar().showMessage(
                f"Configuración de {updated['nombre']} guardada. "
                f"PS {final_stats['hp']} · Atq. {final_stats['ataque']} · "
                f"Def. {final_stats['defensa']} · Vel. {final_stats['velocidad']}",
                9000,
            )
        except Exception as exc:
            self._show_error("No se pudo guardar la configuración", exc)

    def _delete_team(self, team_id: int) -> None:
        team_name = self._selected_cell_text(self.teams_page, 1)
        confirmed = confirm_delete(
            self,
            "Eliminar equipo",
            f"¿Seguro que quieres eliminar el equipo '{team_name}' y sus Pokémon configurados?",
        )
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
                QMessageBox.information(
                    self, "Pokédex vacía",
                    "No hay especies cargadas. Importa primero el catálogo CSV/JSON para poder añadir Pokémon.",
                )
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

    @staticmethod
    def _selected_cell_text(page: CatalogPage, column: int) -> str:
        row = page.table.currentRow()
        item = page.table.item(row, column) if row >= 0 else None
        return item.text() if item is not None else "registro seleccionado"

    def _show_error(self, title: str, error: Exception) -> None:
        QMessageBox.warning(self, title, str(error))
        self.statusBar().showMessage(f"Error: {error}", 8000)
