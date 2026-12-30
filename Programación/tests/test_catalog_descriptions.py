from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_object_and_move_tables_include_descriptions():
    source = (ROOT / "ui" / "main_window.py").read_text(encoding="utf-8")
    assert '["ID", "Nombre", "Categoría", "Descripción", "Efecto"]' in source
    assert '["ID", "Nombre", "Tipo", "Categoría", "Potencia", "Precisión", "PP", "Descripción"]' in source
    assert 'item["descripcion"]' in source
    assert 'item["efecto"]' in source


def test_catalog_tables_support_full_text_and_detail_dialog():
    page = (ROOT / "ui" / "pages" / "catalog_page.py").read_text(encoding="utf-8")
    main = (ROOT / "ui" / "main_window.py").read_text(encoding="utf-8")
    assert "self.table.setWordWrap(True)" in page
    assert 'item.setToolTip("" if value is None else str(value))' in page
    assert "record_double_clicked = Signal(int)" in page
    assert "def _show_catalog_details" in main
    assert "text.setReadOnly(True)" in main


def test_catalog_column_widths_are_configured_for_readability():
    source = (ROOT / "ui" / "main_window.py").read_text(encoding="utf-8")
    assert "self.objects_page.configure_columns({0: 60, 1: 170, 2: 125, 3: 330, 4: 330})" in source
    assert "self.moves_page.configure_columns({0: 55, 1: 155, 2: 100, 3: 105, 4: 80, 5: 90, 6: 55, 7: 370})" in source
