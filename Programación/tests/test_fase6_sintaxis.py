from pathlib import Path
import py_compile


def test_fase6_modules_compile():
    root = Path(__file__).resolve().parents[1]
    modules = [
        root / "services" / "contexto_sesion.py",
        root / "services" / "servicio_permisos.py",
        root / "services" / "servicio_registro_actividad.py",
        root / "services" / "servicio_estadisticas.py",
        root / "repositories" / "catalogo_repository.py",
        root / "controllers" / "catalogo_controller.py",
        root / "controllers" / "estadisticas_controller.py",
        root / "ui" / "pages" / "statistics_page.py",
        root / "ui" / "main_window.py",
    ]
    for module in modules:
        assert module.is_file(), f"No se encuentra el archivo: {module}"
        py_compile.compile(str(module), doraise=True)
