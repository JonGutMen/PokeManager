"""Comprueba que los módulos gráficos de Fase 3/4 compilan."""

from pathlib import Path
import py_compile


def test_fase3_modules_compile():
    root = Path(__file__).resolve().parents[1]
    modules = [
        root / "run_pokemanager.py",
        root / "ui" / "components.py",
        root / "ui" / "dialogs.py",
        root / "ui" / "main_window.py",
        root / "ui" / "styles.py",
        root / "ui" / "pages" / "dashboard_page.py",
        root / "ui" / "pages" / "catalog_page.py",
    ]
    for module in modules:
        assert module.is_file(), f"No se encuentra el archivo: {module}"
        py_compile.compile(str(module), doraise=True)
