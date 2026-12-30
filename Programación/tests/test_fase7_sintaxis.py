"""Comprueba la compilación sintáctica de los módulos nuevos de la Fase 7."""

from pathlib import Path
import py_compile


def test_fase7_modules_compile():
    root = Path(__file__).resolve().parents[1]
    modules = [
        root / "services" / "portapapeles_equipo.py",
        root / "repositories" / "equipo_repository.py",
        root / "repositories" / "pokemon_repository.py",
        root / "controllers" / "equipo_controller.py",
        root / "controllers" / "pokemon_controller.py",
        root / "ui" / "filtcomp_dialogs.py",
        root / "ui" / "pages" / "catalog_page.py",
        root / "ui" / "main_window.py",
    ]
    for module in modules:
        assert module.is_file(), f"No se encuentra el módulo: {module}"
        py_compile.compile(str(module), doraise=True)
