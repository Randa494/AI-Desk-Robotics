"""A small bar chart for one series, drawn with QPainter."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QToolTip, QWidget

from application.styles import INK, LINE, MUTED, SECONDARY


LABEL_HEIGHT = 20
VALUE_HEIGHT = 18
BAR_WIDTH = 28


class BarChart(QWidget):

    def __init__(self):
        super().__init__()
        # (label, value, text shown for the value)
        self.bars = []
        self.setMinimumHeight(120)
        self.setMouseTracking(True)

    def set_bars(self, bars):
        self.bars = bars
        self.update()

    def slot_width(self):
        return self.width() / max(len(self.bars), 1)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        baseline = self.height() - LABEL_HEIGHT
        painter.setPen(QColor(LINE))
        painter.drawLine(0, baseline, self.width(), baseline)

        if not self.bars:
            return

        largest = max(value for _, value, _ in self.bars)
        slot = self.slot_width()

        for index, (label, value, text) in enumerate(self.bars):
            left = index * slot
            painter.setPen(QColor(MUTED))
            painter.drawText(
                QRectF(left, baseline + 2, slot, LABEL_HEIGHT - 2),
                Qt.AlignmentFlag.AlignCenter, label
            )

            if not value:
                continue

            height = max(4, value / largest * (baseline - VALUE_HEIGHT - 4))
            bar = QRectF(
                left + (slot - BAR_WIDTH) / 2, baseline - height,
                BAR_WIDTH, height
            )

            # Rounded at the data end, square on the baseline
            path = QPainterPath()
            path.setFillRule(Qt.FillRule.WindingFill)
            path.addRoundedRect(bar, 4, 4)
            path.addRect(bar.adjusted(0, min(4, height / 2), 0, 0))
            painter.fillPath(path.simplified(), QColor(SECONDARY))

            # Label only the largest and the latest bar; others on hover
            if value == largest or index == len(self.bars) - 1:
                painter.setPen(QColor(INK))
                painter.drawText(
                    QRectF(left, bar.top() - VALUE_HEIGHT, slot, VALUE_HEIGHT),
                    Qt.AlignmentFlag.AlignCenter, text
                )

    def mouseMoveEvent(self, event):
        index = int(event.position().x() // self.slot_width())

        if 0 <= index < len(self.bars):
            label, _, text = self.bars[index]
            QToolTip.showText(
                event.globalPosition().toPoint(), f"{label}: {text}", self
            )
