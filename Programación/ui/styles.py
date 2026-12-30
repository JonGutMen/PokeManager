"""Hoja de estilos centralizada de la interfaz de PokéManager."""

APP_STYLESHEET = r"""
* {
    font-family: "Segoe UI", "Arial", sans-serif;
    font-size: 13px;
}
QMainWindow, QWidget#appRoot {
    background: #f4f6fb;
    color: #20283a;
}
QFrame#sidebar {
    background: #172033;
    border: none;
}
QLabel#brandTitle {
    color: #ffffff;
    font-size: 21px;
    font-weight: 800;
}
QLabel#brandSubtitle {
    color: #aab5cb;
    font-size: 10px;
    letter-spacing: 1px;
}
QLabel#sidebarSection {
    color: #8491aa;
    font-size: 10px;
    font-weight: 700;
    padding: 14px 12px 5px 12px;
}
QPushButton#navButton {
    color: #c9d2e3;
    background: transparent;
    border: none;
    border-radius: 9px;
    text-align: left;
    padding: 11px 13px;
    font-weight: 600;
}
QPushButton#navButton:hover {
    background: #26324a;
    color: #ffffff;
}
QPushButton#navButton:checked {
    background: #4058a8;
    color: #ffffff;
}
QLabel#sidebarFooter {
    color: #8491aa;
    font-size: 11px;
}
QFrame#topbar {
    background: #ffffff;
    border: 1px solid #e8ebf2;
    border-radius: 13px;
}
QLabel#pageTitle {
    color: #20283a;
    font-size: 24px;
    font-weight: 800;
}
QLabel#pageSubtitle {
    color: #7a8498;
    font-size: 12px;
}
QLineEdit#globalSearch, QLineEdit#formInput, QComboBox#formInput {
    background: #f7f8fc;
    border: 1px solid #e2e6ef;
    border-radius: 9px;
    padding: 10px 12px;
    color: #20283a;
    selection-background-color: #536bc0;
}
QLineEdit#globalSearch:focus, QLineEdit#formInput:focus {
    border: 1px solid #647bd0;
    background: #ffffff;
}
QComboBox#formInput {
    background: #ffffff;
    color: #20283a;
    border: 1px solid #d5dce8;
    border-radius: 9px;
    padding: 8px 30px 8px 10px;
    selection-background-color: #e8edff;
    selection-color: #263b7a;
}
QComboBox#formInput:hover, QComboBox#formInput:focus {
    border: 1px solid #91a2d4;
    background: #ffffff;
}
QComboBox#formInput::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 26px;
    background: #f1f4fa;
    border-left: 1px solid #d5dce8;
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
}
QComboBox#formInput QAbstractItemView, QComboBox QAbstractItemView {
    background: #ffffff;
    color: #20283a;
    selection-background-color: #e8edff;
    selection-color: #263b7a;
    border: 1px solid #d5dce8;
    outline: 0;
    padding: 4px;
}
QComboBox#formInput QAbstractItemView::item, QComboBox QAbstractItemView::item {
    min-height: 30px;
    padding: 6px 10px;
    color: #20283a;
}
QComboBox#formInput QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:hover {
    background: #f1f4fb;
    color: #20283a;
}
QComboBox#roleSelector {
    background: #ffffff;
    color: #20283a;
    border: 1px solid #d5dce8;
    border-radius: 9px;
    padding: 8px 34px 8px 12px;
    font-weight: 650;
    selection-background-color: #e8edff;
    selection-color: #263b7a;
}
QComboBox#roleSelector:hover, QComboBox#roleSelector:focus {
    border: 1px solid #91a2d4;
    background: #ffffff;
}
QComboBox#roleSelector::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 28px;
    background: #f1f4fa;
    border-left: 1px solid #d5dce8;
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
}
QComboBox#roleSelector QAbstractItemView {
    background: #ffffff;
    color: #20283a;
    selection-background-color: #e8edff;
    selection-color: #263b7a;
    border: 1px solid #d5dce8;
    outline: 0;
}
QComboBox#roleSelector QAbstractItemView::item {
    min-height: 30px;
    padding: 6px 10px;
}
QComboBox#roleSelector QAbstractItemView::item:hover {
    background: #f1f4fb;
    color: #20283a;
}
QPushButton#primaryButton {
    background: #536bc0;
    color: #ffffff;
    border: none;
    border-radius: 9px;
    padding: 10px 15px;
    font-weight: 700;
}
QPushButton#primaryButton:hover { background: #435ba9; }
QPushButton#secondaryButton {
    background: #eef1fa;
    color: #465a9d;
    border: 1px solid #e0e5f4;
    border-radius: 9px;
    padding: 9px 13px;
    font-weight: 650;
}
QPushButton#secondaryButton:hover { background: #e3e8f8; }
QPushButton:disabled {
    background: #e9ebf1;
    color: #a1a7b5;
    border: none;
}
QFrame#panel, QFrame#statCard, QFrame#welcomeCard {
    background: #ffffff;
    border: 1px solid #e8ebf2;
    border-radius: 14px;
}
QFrame#welcomeCard {
    background: #202d4d;
    border: none;
}
QLabel#panelTitle {
    color: #273149;
    font-size: 15px;
    font-weight: 750;
}
QLabel#mutedText {
    color: #7d879a;
}
QLabel#statValue {
    color: #26314b;
    font-size: 26px;
    font-weight: 800;
}
QLabel#statCaption {
    color: #808a9d;
    font-size: 11px;
}
QLabel#welcomeTitle {
    color: #ffffff;
    font-size: 23px;
    font-weight: 800;
}
QLabel#welcomeText {
    color: #d3dbef;
    font-size: 12px;
}
QLabel#emptyIcon {
    color: #8d9ac0;
    font-size: 30px;
    font-weight: 700;
}
QLabel#emptyTitle {
    color: #36415a;
    font-size: 15px;
    font-weight: 750;
}
QLabel#emptyText {
    color: #8490a3;
    font-size: 12px;
}
QTableWidget {
    background: #ffffff;
    alternate-background-color: #fafbfe;
    border: 1px solid #e8ebf2;
    border-radius: 10px;
    gridline-color: #edf0f5;
    color: #344057;
    selection-background-color: #e8edff;
    selection-color: #263b7a;
}
QHeaderView::section {
    background: #f7f8fc;
    color: #68748a;
    border: none;
    border-bottom: 1px solid #e8ebf2;
    padding: 11px 9px;
    font-weight: 700;
}
QStatusBar {
    background: #f4f6fb;
    color: #7c8799;
    border: none;
}
QDialog {
    background: #ffffff;
}
QDialog QLabel {
    color: #303b52;
}
QDialogButtonBox QPushButton {
    min-width: 90px;
    padding: 8px 12px;
    border-radius: 8px;
}
QScrollArea { border: none; background: transparent; }
"""
