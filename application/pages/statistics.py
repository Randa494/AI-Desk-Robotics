from datetime import date, timedelta

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QGridLayout, QWidget

from application.styles import LINE, STATUS_COLORS
from application.widgets import (
    create_card, create_page, create_table, duration, fill_table, plain_label
)


class Timeline(QWidget):
    """One day as a strip, coloured by focus status."""

    def __init__(self):
        super().__init__()
        self.periods = []
        self.setMinimumHeight(34)

    def set_periods(self, periods):
        self.periods = periods
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(LINE))

        if not self.periods:
            return

        first = self.periods[0][1]
        total = (max(p[2] for p in self.periods) - first).total_seconds()

        for status, start, end in self.periods:
            x = (start - first).total_seconds() / total * self.width()
            width = (end - start).total_seconds() / total * self.width()
            painter.fillRect(
                QRectF(x, 0, max(width, 1), self.height()),
                QColor(STATUS_COLORS[status])
            )


class StatisticsPage:

    def __init__(self, store):
        self.store = store
        self.widget, layout = create_page()

        figures = QGridLayout()
        figures.setSpacing(12)
        layout.addLayout(figures)
        self.figures = {}

        names = ["Focused", "Distracted", "Away", "Distractions", "Focus"]

        for column, name in enumerate(names):
            card, box = create_card(f"{name} today")
            self.figures[name] = plain_label("-", "figure")
            box.addWidget(self.figures[name])
            figures.addWidget(card, 0, column)

        card, box = create_card("Today, from first to last record")
        self.timeline = Timeline()
        box.addWidget(self.timeline)
        self.range_label = plain_label("", "hint")
        box.addWidget(self.range_label)
        layout.addWidget(card)

        card, box = create_card("Last 7 days")
        self.week = create_table(
            ["Day", "Focused", "Distracted", "Away", "Distractions", "Focus"]
        )
        box.addWidget(self.week)
        layout.addWidget(card, 1)

        layout.addWidget(plain_label(
            "Focus is the focused share of the time you were at the desk. "
            "It is an estimate from head and eye direction.", "hint"
        ))

    def refresh(self, running_session=None):
        today = date.today()
        summary = self.store.focus_summary(today, running_session)
        periods = self.store.focus_periods(today, running_session)

        def percent(value):
            return "-" if value is None else f"{value}%"

        seconds = summary["seconds"]
        self.figures["Focused"].setText(duration(seconds["FOCUSED"]))
        self.figures["Distracted"].setText(duration(seconds["DISTRACTED"]))
        self.figures["Away"].setText(duration(seconds["AWAY"]))
        self.figures["Distractions"].setText(str(summary["distractions"]))
        self.figures["Focus"].setText(percent(summary["focus_percent"]))

        self.timeline.set_periods(periods)
        self.range_label.setText(
            f"{periods[0][1]:%H:%M} to {max(p[2] for p in periods):%H:%M}"
            "     green: focused, orange: distracted, grey: away"
            if periods else "No records yet today"
        )

        rows = []

        for back in range(7):
            day = today - timedelta(days=back)
            data = self.store.focus_summary(day, running_session)
            values = data["seconds"]
            rows.append((day.isoformat(), [
                f"{day:%a %d %b}",
                duration(values["FOCUSED"]),
                duration(values["DISTRACTED"]),
                duration(values["AWAY"]),
                str(data["distractions"]),
                percent(data["focus_percent"]),
            ]))

        fill_table(self.week, rows)
