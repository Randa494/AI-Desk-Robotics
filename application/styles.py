"""Dark navy theme: all colours and style sheets live here."""

from PySide6.QtGui import QColor, QPalette


BACKGROUND = "#0B1120"
SIDEBAR = "#111827"
CARD = "#1E293B"
FIELD = "#0F172A"
LINE = "#2B3A52"

ACCENT = "#22D3EE"      # primary (cyan)
SECONDARY = "#3B82F6"   # blue
SUCCESS = "#4ADE80"
WARNING = "#FB923C"
DANGER = "#F87171"

INK = "#F8FAFC"         # main text
MUTED = "#94A3B8"       # secondary text

STATUS_COLORS = {
    "FOCUSED": SUCCESS,
    "DISTRACTED": WARNING,
    "AWAY": MUTED,
    "CHECKING": "#FACC15",
    "CALIBRATING": ACCENT,
}


def apply_theme(app):
    """Fusion plus a dark palette, so native controls (spin boxes, calendar,
    message boxes) match the style sheet."""

    app.setStyle("Fusion")

    palette = QPalette()

    for role, color in {
        QPalette.ColorRole.Window: BACKGROUND,
        QPalette.ColorRole.WindowText: INK,
        QPalette.ColorRole.Base: FIELD,
        QPalette.ColorRole.AlternateBase: CARD,
        QPalette.ColorRole.Text: INK,
        QPalette.ColorRole.Button: CARD,
        QPalette.ColorRole.ButtonText: INK,
        QPalette.ColorRole.Highlight: SECONDARY,
        QPalette.ColorRole.HighlightedText: INK,
        QPalette.ColorRole.PlaceholderText: MUTED,
        QPalette.ColorRole.ToolTipBase: CARD,
        QPalette.ColorRole.ToolTipText: INK,
    }.items():
        palette.setColor(role, QColor(color))

    app.setPalette(palette)


APP_STYLE = f"""
QMainWindow, QDialog, QMessageBox {{ background-color: {BACKGROUND}; }}

QWidget {{
    color: {INK};
    font-family: "Segoe UI";
    font-size: 14px;
}}

/* ---- sidebar and header ---- */
QFrame#sidebar {{ background-color: {SIDEBAR}; border: none; }}
QFrame#header {{ border: none; border-bottom: 1px solid {LINE}; }}

QLabel#title {{ font-size: 17px; font-weight: 700; }}
QLabel#page_title {{ font-size: 21px; font-weight: 600; }}

QPushButton#nav_button {{
    background: transparent;
    border: none;
    border-radius: 10px;
    text-align: left;
    padding: 11px 14px;
    color: {MUTED};
}}
QPushButton#nav_button:hover {{ background-color: {CARD}; color: {INK}; }}
QPushButton#nav_button:checked {{
    background-color: #123043;
    color: {ACCENT};
    font-weight: 600;
}}

QLabel#pill {{
    border: 1px solid {LINE};
    border-radius: 14px;
    padding: 5px 14px;
    font-size: 12px;
    font-weight: 600;
}}

QFrame#separator {{
    background-color: {LINE};
    border: none;
    max-height: 1px;
    margin: 4px 10px;
}}

/* ---- cards and text ---- */
QFrame#panel, QFrame#welcome {{
    background-color: {CARD};
    border: 1px solid {LINE};
    border-radius: 14px;
}}
QFrame#panel:hover {{ border-color: #3D5274; }}
QFrame#welcome {{
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #173256, stop:1 {CARD});
}}

QLabel#panel_title {{ font-size: 13px; font-weight: 600; color: {MUTED}; }}
QLabel#welcome_title {{ font-size: 24px; font-weight: 700; }}
QLabel#status_value {{ font-size: 24px; font-weight: 700; }}
QLabel#figure {{ font-size: 28px; font-weight: 600; }}
QLabel#hint {{ color: {MUTED}; font-size: 12px; }}

QLabel#camera_placeholder {{
    background-color: {FIELD};
    border-radius: 10px;
    color: {MUTED};
}}

/* ---- buttons ---- */
QPushButton {{
    background-color: #27364F;
    border: 1px solid {LINE};
    border-radius: 9px;
    padding: 8px 18px;
}}
QPushButton:hover {{ background-color: #324563; border-color: {SECONDARY}; }}
QPushButton:pressed {{ background-color: #1E2C45; }}
QPushButton:disabled {{
    background-color: #192335;
    color: #5B6B84;
    border-color: #223047;
}}

QPushButton#primary {{
    background-color: {ACCENT};
    border-color: {ACCENT};
    color: {BACKGROUND};
    font-weight: 600;
}}
QPushButton#primary:hover {{ background-color: #67E8F9; }}
QPushButton#primary:disabled {{
    background-color: #164E5C;
    border-color: #164E5C;
    color: #7FA6B0;
}}

QPushButton#danger {{ color: {DANGER}; }}
QPushButton#danger:hover {{ border-color: {DANGER}; }}
QPushButton#danger:disabled {{ color: #5B6B84; }}

/* ---- banner, inputs, lists ---- */
QFrame#banner {{
    background-color: #2A1F17;
    border: 1px solid {WARNING};
    border-radius: 10px;
}}

QLineEdit, QComboBox {{
    background-color: {FIELD};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 6px 10px;
}}
QLineEdit:focus, QComboBox:focus {{ border-color: {ACCENT}; }}

QTableWidget, QListWidget {{
    background-color: {FIELD};
    border: 1px solid {LINE};
    border-radius: 10px;
    gridline-color: {LINE};
    selection-background-color: #1D4E89;
    alternate-background-color: #141F36;
    outline: none;
}}
QTableWidget::item {{ padding: 0 10px; }}
QListWidget {{ padding: 4px; }}
QListWidget::item {{ padding: 4px 6px; }}

QTableWidget::indicator, QCheckBox::indicator {{
    width: 14px;
    height: 14px;
    border: 1px solid {MUTED};
    border-radius: 4px;
    background: {FIELD};
}}
QTableWidget::indicator:checked, QCheckBox::indicator:checked {{
    background: {SUCCESS};
    border-color: {SUCCESS};
}}

QHeaderView::section {{
    background-color: {CARD};
    color: {MUTED};
    border: none;
    border-bottom: 1px solid {LINE};
    padding: 10px 12px;
    font-weight: 600;
}}

QProgressBar {{
    background-color: {FIELD};
    border: none;
    border-radius: 5px;
    max-height: 10px;
}}
QProgressBar::chunk {{ background-color: {SUCCESS}; border-radius: 5px; }}

QProgressBar#calibration, QProgressBar#battery {{
    max-height: 18px; text-align: center;
}}
QProgressBar#calibration::chunk {{ background-color: {SECONDARY}; }}

QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; }}

QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{
    background: #33445F;
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""
