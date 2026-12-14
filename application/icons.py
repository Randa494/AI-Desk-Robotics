"""Line icons drawn from inline SVG, so no image files are needed."""

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from application.styles import ACCENT, MUTED


SHAPES = {
    "overview": '<rect x="3" y="3" width="8" height="8" rx="2"/>'
                '<rect x="13" y="3" width="8" height="8" rx="2"/>'
                '<rect x="3" y="13" width="8" height="8" rx="2"/>'
                '<rect x="13" y="13" width="8" height="8" rx="2"/>',
    "focus": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/>'
             '<circle cx="12" cy="12" r="3"/>',
    "statistics": '<path d="M4 20V10M12 20V4M20 20v-7"/>',
    "schedule": '<rect x="3" y="5" width="18" height="16" rx="2"/>'
                '<path d="M3 10h18M8 3v4M16 3v4"/>',
    "reminders": '<path d="M6 17V11a6 6 0 0 1 12 0v6l2 2H4z"/>'
                 '<path d="M10 22h4"/>',
    "tasks": '<rect x="3" y="3" width="18" height="18" rx="3"/>'
             '<path d="M8 12l3 3 5-6"/>',
    "pc": '<rect x="3" y="4" width="18" height="12" rx="2"/>'
          '<path d="M9 20h6M12 16v4"/>',
    "home": '<path d="M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6"/>',
    "robot": '<rect x="4" y="8" width="16" height="12" rx="3"/>'
             '<path d="M12 8V4M2 13v3M22 13v3M9 17h6"/>'
             '<circle cx="12" cy="3" r="1"/>'
             '<circle cx="9" cy="13" r="1"/><circle cx="15" cy="13" r="1"/>',
    "settings": '<path d="M4 6h10M18 6h2M4 12h2M10 12h10M4 18h12M20 18h0"/>'
                '<circle cx="16" cy="6" r="2"/><circle cx="8" cy="12" r="2"/>'
                '<circle cx="18" cy="18" r="2"/>',
}


def pixmap(name, color, size=20):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round">'
        f'{SHAPES[name]}</svg>'
    )

    # Twice the size keeps the lines sharp on high-DPI screens
    result = QPixmap(size * 2, size * 2)
    result.fill(Qt.GlobalColor.transparent)

    painter = QPainter(result)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()

    result.setDevicePixelRatio(2)
    return result


def nav_icon(name):
    """Grey normally, cyan when the page is selected."""

    icon = QIcon()
    icon.addPixmap(pixmap(name, MUTED), QIcon.Mode.Normal, QIcon.State.Off)
    icon.addPixmap(pixmap(name, ACCENT), QIcon.Mode.Normal, QIcon.State.On)
    return icon
