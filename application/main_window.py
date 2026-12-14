import uuid
from datetime import date, datetime, timedelta

from PySide6.QtCore import QSize, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStyle,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

import connections
from application.alarm import ReminderPopup, Sound
from application.backend_bridge import BackendBridge
from application.styles import APP_STYLE, MUTED, SUCCESS, ACCENT, apply_theme
from application.camera_worker import CameraWorker
from application.data_store import DataStore
from application.focus_session import FocusSession
from application.icons import nav_icon, pixmap
from application.pages.monitoring import MonitoringPage
from application.pages.overview import OverviewPage
from application.pages.pc import PcPage
from application.pages.planner import RemindersPage, SchedulePage
from application.pages.robot import RobotPage
from application.pages.settings import SettingsPage
from application.pages.smart_home import SmartHomePage
from application.pages.statistics import StatisticsPage
from application.pages.tasks import TasksPage
from application.widgets import plain_label
from assistant.commands import execute


REMINDER_CHECK_MS = 5000


class MainWindow(QMainWindow):

    def __init__(self, store=None):
        super().__init__()

        self.setWindowTitle("AI Desk Robot")
        self.resize(1240, 800)
        self.setMinimumSize(1000, 660)
        apply_theme(QApplication.instance())
        self.setStyleSheet(APP_STYLE)

        self.store = store or DataStore()
        self.camera_worker = None
        self.camera_failed = False
        self.session = FocusSession(self.store)
        # Reminders shown in the banner that can still be snoozed
        self.snoozable = []
        self.tasks_snoozable = False
        self.sound = Sound()

        self.setup_pages()
        self.setup_ui()
        self.setup_notifications()

        # Started by connect_backend(), stays open until the window closes
        self.backend = BackendBridge(self)
        self.backend.connection_changed.connect(self.set_backend_status)
        self.backend.response_received.connect(self.handle_response)

        self.monitoring.start_button.clicked.connect(self.start_monitoring)
        self.monitoring.stop_button.clicked.connect(self.stop_monitoring)
        self.monitoring.recalibrate_button.clicked.connect(self.recalibrate)
        self.settings_page.test_button.clicked.connect(self.test_alert)

        self.popup = ReminderPopup(self)
        self.popup.snoozed.connect(self.snooze_reminders)
        self.popup.done.connect(self.dismiss_banner)

        self.reminder_timer = QTimer(self)
        self.reminder_timer.timeout.connect(self.check_reminders)
        self.reminder_timer.start(REMINDER_CHECK_MS)
        QTimer.singleShot(0, self.check_reminders)

        self.statistics_timer = QTimer(self)
        self.statistics_timer.timeout.connect(self.refresh_statistics)
        self.statistics_timer.start(REMINDER_CHECK_MS)

        self.load_history()
        self.refresh_statistics()

        if self.store.load_warning:
            self.notify("Saved data", self.store.load_warning)

    # ---------- layout ----------

    def setup_pages(self):
        self.overview = OverviewPage(self.store)
        self.monitoring = MonitoringPage()
        self.statistics = StatisticsPage(self.store)
        self.schedule = SchedulePage(self.store, self.refresh_plans)
        self.reminders = RemindersPage(self.store, self.refresh_plans)
        self.tasks = TasksPage(self.store, self.refresh_plans)
        self.pc = PcPage()
        self.smart_home = SmartHomePage()
        self.robot = RobotPage()
        self.settings_page = SettingsPage(self.store)

        # (name, icon, page)
        self.pages = [
            ("Overview", "overview", self.overview),
            ("Focus Monitoring", "focus", self.monitoring),
            ("Statistics", "statistics", self.statistics),
            ("Schedule", "schedule", self.schedule),
            ("Reminders", "reminders", self.reminders),
            ("Tasks", "tasks", self.tasks),
            ("PC Control", "pc", self.pc),
            ("Smart Home", "home", self.smart_home),
            ("Robot Control", "robot", self.robot),
            ("Settings", "settings", self.settings_page),
        ]

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 20, 14, 18)
        side_layout.setSpacing(4)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(pixmap("robot", ACCENT, 32))
        title = QLabel("AI Desk Robot")
        title.setObjectName("title")
        brand.addWidget(logo)
        brand.addWidget(title, 1)
        side_layout.addLayout(brand)
        side_layout.addSpacing(22)

        self.stack = QStackedWidget()
        self.nav_group = QButtonGroup(self)

        for index, (text, icon, page) in enumerate(self.pages):
            button = QPushButton(f"  {text}")
            button.setIcon(nav_icon(icon))
            button.setIconSize(QSize(20, 20))
            button.setObjectName("nav_button")
            button.setCheckable(True)
            self.nav_group.addButton(button, index)
            # Lines between the groups of pages
            if text in ("Schedule", "PC Control", "Settings"):
                line = QFrame()
                line.setObjectName("separator")
                line.setFixedHeight(1)
                side_layout.addWidget(line)

            side_layout.addWidget(button)
            self.stack.addWidget(page.widget)

        self.nav_group.idClicked.connect(self.show_page)
        self.nav_group.button(0).setChecked(True)

        side_layout.addStretch()
        root.addWidget(sidebar)

        # Page area
        content = QWidget()
        outer_layout = QVBoxLayout(content)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        header = QFrame()
        header.setObjectName("header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 14, 24, 14)
        self.page_title = QLabel(self.pages[0][0])
        self.page_title.setObjectName("page_title")
        self.backend_status = QLabel()
        self.backend_status.setObjectName("pill")
        header_layout.addWidget(self.page_title)
        header_layout.addStretch()
        header_layout.addWidget(self.backend_status)
        outer_layout.addWidget(header)

        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(20, 18, 20, 18)
        content_layout.setSpacing(14)
        outer_layout.addLayout(content_layout, 1)

        self.banner = QFrame()
        self.banner.setObjectName("banner")
        banner_layout = QHBoxLayout(self.banner)
        self.banner_label = plain_label()
        banner_layout.addWidget(self.banner_label, 1)
        self.snooze_buttons = []

        for minutes in (5, 10):
            snooze = QPushButton(f"Snooze {minutes} min")
            snooze.clicked.connect(
                lambda checked=False, m=minutes: self.snooze_reminders(m)
            )
            snooze.hide()
            banner_layout.addWidget(snooze)
            self.snooze_buttons.append(snooze)

        dismiss = QPushButton("Dismiss")
        dismiss.clicked.connect(self.dismiss_banner)
        banner_layout.addWidget(dismiss)
        self.banner.hide()

        content_layout.addWidget(self.banner)
        content_layout.addWidget(self.stack, 1)
        root.addWidget(content, 1)

        self.set_backend_status(False)

    def show_page(self, index):
        self.stack.setCurrentIndex(index)
        self.page_title.setText(self.pages[index][0])
        # Lists depend on the current time, so rebuild them when opened
        self.refresh_plans()
        self.refresh_statistics()

    def load_history(self):
        for row in reversed(self.store.recent_focus_log()):
            when = row["at"].replace("T", "  ")
            self.monitoring.history_log.insertItem(
                0, f"{when}  {row['status']}"
            )
            self.monitoring.color_history(row["status"])

    def refresh_statistics(self):
        self.overview.show_today(self.session.today())
        self.statistics.refresh(self.session.current)

        today = date.today()
        week = []

        for back in range(6, -1, -1):
            day = today - timedelta(days=back)
            summary = self.store.focus_summary(day, self.session.current)
            week.append((day, summary["seconds"]["FOCUSED"]))

        self.overview.show_activity(
            self.store.sessions_on(today),
            self.store.recent_focus_log(5),
            week
        )

    def refresh_plans(self):
        self.overview.refresh()
        self.schedule.refresh()
        self.reminders.refresh()
        self.tasks.refresh()

    # ---------- notifications ----------

    def setup_notifications(self):
        self.tray = None

        if QSystemTrayIcon.isSystemTrayAvailable():
            icon = self.style().standardIcon(
                QStyle.StandardPixmap.SP_MessageBoxInformation
            )
            self.tray = QSystemTrayIcon(icon, self)
            self.tray.setToolTip("AI Desk Robot")
            self.tray.show()

    def notify(self, title, message, desktop=False):
        """Silent in-app banner. desktop=True adds the Windows notification,
        which has its own sound, so it is used for reminders only."""

        self.monitoring.add_message(f"{title}: {message}")

        if not self.store.settings["alerts_enabled"]:
            return

        # The banner stays until dismissed, so nothing is missed
        earlier = self.banner_label.text()
        line = f"{title}: {message}"
        lines = (earlier.split("\n") if earlier else []) + [line]
        self.banner_label.setText("\n".join(lines[-4:]))
        self.banner.show()

        if desktop and self.tray is not None:
            self.tray.showMessage(title, message)

    def dismiss_banner(self):
        self.banner_label.clear()
        self.banner.hide()
        self.set_snoozable([])
        self.sound.stop()
        self.popup.hide()
        self.popup.message.setText("")

    def set_snoozable(self, item_ids, tasks=False):
        self.snoozable = item_ids
        self.tasks_snoozable = tasks

        for snooze in self.snooze_buttons:
            snooze.setVisible(bool(item_ids) or tasks)

    def snooze_reminders(self, minutes):
        for item_id in self.snoozable:
            self.store.snooze_reminder(item_id, minutes)

        if self.tasks_snoozable:
            self.store.snooze_task_reminder(minutes)

        self.dismiss_banner()
        self.refresh_plans()

    def check_reminders(self):
        due = self.store.take_due_reminders()
        tasks = self.store.take_due_task_reminder()
        titles = [item["title"] for item in due]

        for item in due:
            text = item["title"]

            if item["description"]:
                text += f" - {item['description']}"

            self.notify("Reminder", text, desktop=True)

        if tasks:
            names = ", ".join(task["title"] for task in tasks)
            text = f"Not finished yet ({len(tasks)}): {names}"
            self.notify("Tasks", text, desktop=True)
            titles.append(text)

        if titles:
            self.set_snoozable(
                self.snoozable + [item["id"] for item in due],
                self.tasks_snoozable or bool(tasks)
            )
            self.ring(titles)

        if due:
            self.refresh_plans()

    def ring(self, titles):
        """Pop-up and repeating sound for reminders that are due."""

        if not self.store.settings["alerts_enabled"]:
            return

        earlier = self.popup.message.text()
        lines = ([earlier] if earlier else []) + titles
        self.popup.message.setText("\n".join(lines))
        self.popup.show()
        self.popup.raise_()
        self.popup.activateWindow()
        # Flashes the taskbar button when another program is in front
        QApplication.alert(self.popup)

        if self.store.settings["alert_sound"]:
            self.sound.play(repeat=True)

    def test_alert(self):
        """Try the notification and sound with the saved settings."""

        self.notify("Test", "This is how a reminder sounds", desktop=True)

        if (self.store.settings["alerts_enabled"]
                and self.store.settings["alert_sound"]):
            self.sound.play()

    # ---------- monitoring ----------

    def start_monitoring(self):
        if self.camera_worker is not None:
            return

        self.monitoring.camera_label.setText("Starting camera...")
        self.camera_failed = False
        self.session.start()

        self.camera_worker = CameraWorker(
            settings=dict(self.store.settings)
        )
        worker = self.camera_worker

        worker.frame_ready.connect(self.monitoring.show_frame)
        worker.analysis_ready.connect(self.update_analysis)
        worker.event_ready.connect(self.handle_event)
        worker.error_occurred.connect(self.handle_camera_error)
        worker.finished.connect(self.camera_finished)

        worker.start()

        self.monitoring.set_running(True)
        self.overview.set_monitoring(True)

    def stop_monitoring(self):
        if self.camera_worker is not None:
            self.camera_worker.requestInterruption()
            self.monitoring.stop_button.setEnabled(False)

    def recalibrate(self):
        if self.camera_worker is not None:
            self.camera_worker.request_recalibration()
            self.monitoring.add_message(
                "Recalibrating: sit normally and look at the screen"
            )

    def update_analysis(self, result):
        self.monitoring.show_analysis(result)
        self.overview.set_focus(result["status"])
        if self.session.record(result["status"]):
            self.monitoring.add_history(result["status"])

    def connect_backend(self):
        self.backend.start()

    def handle_event(self, event):
        self.backend.send_event(event)
        status = event["data"]["status"]

        if (status == "DISTRACTED"
                and self.store.settings["distraction_alert"]):
            self.notify("Focus", "You seem distracted")

    def set_backend_status(self, connected):
        if connected:
            text, color = "● AI Backend Connected", SUCCESS
        else:
            text, color = "● AI Backend Offline", MUTED

        self.backend_status.setText(text)
        self.backend_status.setStyleSheet(
            f"color: {color};"
        )
        self.overview.set_connection(connected)
        self.robot.set_connection(connected)

    def handle_response(self, response):
        if response.get("event") == "COMMAND":
            self.handle_command(response)
        else:
            self.notify("Robot", response["data"]["message"])

    def handle_command(self, command):
        """A voice command from the AI backend. The result is sent back."""

        def finish(ok, message):
            self.finish_command(command["event_id"], ok, message)

        def robot(name, value=""):
            # Answered later, when the device replies
            self.robot.send(
                f"Voice: {name} {value}".strip(), name, value, finish
            )
            return None, ""

        def home(device, on):
            self.smart_home.send(device, on, finish)
            return None, ""

        if not connections.ALLOW_VOICE_COMMANDS:
            finish(False, "Voice commands are turned off in connections.py")
            return

        ok, message = execute(
            command["data"], self.store, robot, home
        )
        self.refresh_plans()

        if ok is not None:
            finish(ok, message)

    def finish_command(self, command_id, ok, message):
        self.notify("Voice command", message)
        self.backend.send_event({
            "event_id": str(uuid.uuid4()),
            "event": "COMMAND_RESULT",
            "source": "laptop_app",
            "timestamp": datetime.now().astimezone().isoformat(),
            "data": {"command_id": command_id, "ok": ok, "message": message},
        })

    def handle_camera_error(self, message):
        self.camera_failed = True
        self.monitoring.show_error(message)

    def camera_finished(self):
        self.camera_worker = None
        self.session.end()
        self.refresh_statistics()

        self.monitoring.set_running(False)
        # Keep the error message on screen if the camera failed
        self.monitoring.show_stopped(self.camera_failed)
        self.overview.set_monitoring(False)

    def closeEvent(self, event):
        if self.camera_worker is not None:
            self.camera_worker.requestInterruption()
            self.camera_worker.wait()

        self.backend.stop()
        self.sound.stop()
        self.popup.hide()
        self.session.end()
        self.reminder_timer.stop()
        self.statistics_timer.stop()

        if self.tray is not None:
            self.tray.hide()

        event.accept()
