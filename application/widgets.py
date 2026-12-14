"""Small building blocks shared by the pages."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGraphicsDropShadowEffect,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from application.styles import INK, STATUS_COLORS


def add_shadow(widget):
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(24)
    effect.setOffset(0, 4)
    effect.setColor(QColor(0, 0, 0, 90))
    widget.setGraphicsEffect(effect)


def create_card(title, shadow=True):
    """A panel with a title. Returns (card, its layout)."""

    card = QFrame()
    card.setObjectName("panel")

    if shadow:
        add_shadow(card)

    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)

    heading = QLabel(title)
    heading.setObjectName("panel_title")
    layout.addWidget(heading)

    return card, layout


def plain_label(text="", name=None):
    """A wrapping label that never interprets its text as HTML."""

    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)

    if name:
        label.setObjectName(name)

    return label


def set_status(label, text, status=None):
    """Show text in the colour of a focus status (by default, the text)."""

    label.setText(text)
    label.setStyleSheet(
        f"color: {STATUS_COLORS.get(status or text, INK)};"
    )


def create_page():
    """An empty page; the window header shows its name."""

    page = QWidget()

    layout = QVBoxLayout(page)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(16)

    return page, layout


def create_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().hide()
    table.verticalHeader().setDefaultSectionSize(40)
    table.setShowGrid(False)
    table.setAlternatingRowColors(True)
    table.horizontalHeader().setDefaultAlignment(
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    )
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.horizontalHeader().setSectionResizeMode(
        0, QHeaderView.ResizeMode.Stretch
    )

    for column in range(1, len(headers)):
        table.horizontalHeader().setSectionResizeMode(
            column, QHeaderView.ResizeMode.ResizeToContents
        )

    return table


def fill_table(table, rows):
    """rows: list of (item_id, [cell texts])."""

    table.setRowCount(len(rows))

    for row, (item_id, cells) in enumerate(rows):
        for column, text in enumerate(cells):
            cell = QTableWidgetItem(text)
            cell.setData(Qt.ItemDataRole.UserRole, item_id)
            table.setItem(row, column, cell)


def selected_id(table):
    items = table.selectedItems()

    return items[0].data(Qt.ItemDataRole.UserRole) if items else None


def button(text, style=None):
    result = QPushButton(text)

    if style:
        result.setObjectName(style)

    return result


def duration(seconds):
    minutes = int(seconds // 60)

    if minutes >= 60:
        return f"{minutes // 60} h {minutes % 60} min"

    return f"{minutes} min" if minutes else f"{int(seconds)} s"
