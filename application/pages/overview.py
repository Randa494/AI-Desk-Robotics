from datetime import datetime

from PySide6.QtWidgets import (
    QFrame, QGridLayout, QProgressBar, QScrollArea, QVBoxLayout, QWidget
)

from application.charts import BarChart
from application.data_store import parse_time
from application.widgets import (
    add_shadow, create_card, create_page, duration, plain_label, set_status
)


def greeting(now):
    if now.hour < 12:
        return "Good morning"

    return "Good afternoon" if now.hour < 18 else "Good evening"


class OverviewPage:

    def __init__(self, store):
        self.store = store
        self.widget, layout = create_page()

        # Scrolls when the window is small
        body = QWidget()
        grid = QGridLayout(body)
        grid.setContentsMargins(4, 4, 4, 4)
        grid.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(body)
        layout.addWidget(scroll)

        # Welcome
        welcome = QFrame()
        welcome.setObjectName("welcome")
        add_shadow(welcome)
        box = QVBoxLayout(welcome)
        box.setContentsMargins(20, 12, 20, 12)
        box.setSpacing(2)
        self.greeting_label = plain_label("", "welcome_title")
        self.date_label = plain_label("", "hint")
        box.addWidget(self.greeting_label)
        box.addWidget(self.date_label)
        grid.addWidget(welcome, 0, 0, 1, 2)

        card, box = create_card("Focus Status")
        self.focus_label = plain_label("Not Started", "status_value")
        self.system_label = plain_label("Monitoring is off", "hint")
        box.addWidget(self.focus_label)
        box.addWidget(self.system_label)
        box.addStretch()
        grid.addWidget(card, 1, 0)

        card, box = create_card("Backend Connection")
        self.connection_label = plain_label("Offline", "status_value")
        self.connection_hint = plain_label("", "hint")
        box.addWidget(self.connection_label)
        box.addWidget(self.connection_hint)
        box.addStretch()
        grid.addWidget(card, 1, 1)

        card, box = create_card("Upcoming Schedule")
        self.appointments_label = plain_label()
        box.addWidget(self.appointments_label)
        box.addStretch()
        grid.addWidget(card, 2, 0)

        card, box = create_card("Upcoming Reminders")
        self.reminders_label = plain_label()
        box.addWidget(self.reminders_label)
        box.addStretch()
        grid.addWidget(card, 2, 1)

        card, box = create_card("Today's Tasks")
        self.tasks_label = plain_label()
        box.addWidget(self.tasks_label)
        box.addStretch()
        grid.addWidget(card, 3, 0)

        card, box = create_card("Recent Focus History")
        self.history_label = plain_label()
        box.addWidget(self.history_label)
        box.addStretch()
        grid.addWidget(card, 3, 1)

        card, box = create_card("Daily Productivity Summary")
        self.today_label = plain_label()
        self.focus_bar = QProgressBar()
        self.focus_bar.setRange(0, 100)
        self.focus_bar.setTextVisible(False)
        self.percent_label = plain_label("", "hint")
        box.addWidget(self.today_label)
        box.addWidget(self.focus_bar)
        box.addWidget(self.percent_label)
        self.sessions_label = plain_label()
        box.addWidget(self.sessions_label)
        grid.addWidget(card, 4, 0)

        card, box = create_card("Focused Minutes, Last 7 Days")
        self.week_chart = BarChart()
        box.addWidget(self.week_chart)
        grid.addWidget(card, 4, 1)

        grid.setRowStretch(5, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        self.set_connection(False)
        self.refresh()

    def set_monitoring(self, running):
        self.system_label.setText(
            "Monitoring is running" if running else "Monitoring is off"
        )

        if not running:
            set_status(self.focus_label, "Not Started")

    def set_focus(self, status):
        set_status(self.focus_label, status)

    def set_connection(self, connected):
        set_status(
            self.connection_label,
            "Connected" if connected else "Offline",
            "FOCUSED" if connected else "AWAY"
        )
        self.connection_hint.setText(
            "The AI backend is receiving focus events" if connected
            else "Waiting for the AI backend"
        )

    def show_today(self, summary):
        seconds = summary["seconds"]
        percent = summary["focus_percent"]

        self.today_label.setText(
            f"Focused {duration(seconds['FOCUSED'])}      "
            f"Distracted {duration(seconds['DISTRACTED'])}      "
            f"Away {duration(seconds['AWAY'])}      "
            f"Distractions {summary['distractions']}"
        )
        self.focus_bar.setValue(percent or 0)
        self.percent_label.setText(
            "No focus records yet today" if percent is None
            else f"{percent}% of your time at the desk was focused"
        )

    def show_activity(self, sessions, history, week):
        """history: newest log rows. week: (day, focused seconds) pairs."""

        self.sessions_label.setText(f"Focus sessions today: {sessions}")
        today = f"{datetime.now():%Y-%m-%d}"

        # Older entries also show their date
        self.history_label.setText("\n".join(
            f"{row['at'][11:16] if row['at'].startswith(today) else row['at'][:16].replace('T', '  ')}"
            f"    {row['status']}"
            for row in history
        ) or "No focus history yet")
        self.week_chart.set_bars([
            (f"{day:%a}", seconds, duration(seconds))
            for day, seconds in week
        ])

    def refresh(self):
        now = datetime.now()
        self.greeting_label.setText(greeting(now))
        self.date_label.setText(f"{now:%A, %d %B %Y}")

        self.appointments_label.setText("\n".join(
            f"{parse_time(item['start']):%a %d %b, %H:%M}"
            f"-{parse_time(item['end']):%H:%M}    "
            f"{item['title']}  ({item['priority']})"
            for item in self.store.upcoming_appointments()
        ) or "No upcoming appointments")

        self.reminders_label.setText("\n".join(
            f"{parse_time(item['when']):%d %b, %H:%M}    {item['title']}"
            for item in self.store.upcoming_reminders()
        ) or "No upcoming reminders")

        tasks = self.store.tasks_for_today()
        done = sum(bool(task["done_on"]) for task in tasks)
        lines = [
            f"{'✓' if task['done_on'] else '○'}  {task['title']}"
            for task in tasks[:6]
        ]

        if len(tasks) > 6:
            lines.append(f"and {len(tasks) - 6} more")

        self.tasks_label.setText(
            "\n".join([f"{done} of {len(tasks)} done", *lines])
            if tasks else "No tasks for today"
        )
