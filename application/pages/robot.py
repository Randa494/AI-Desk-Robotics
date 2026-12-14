"""Robot Control: status, mode, manual control and the commands sent."""

from datetime import datetime

from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLineEdit, QProgressBar
)

from application.sender import Sender
from application.widgets import (
    button, create_card, create_page, create_table, fill_table, plain_label
)
from robot_control.link import MODES, RobotLink


# (button text, command)
CONTROLS = [
    [("Wake up", "wake"), ("Sleep", "sleep")],
    [("LED on", "led_on"), ("LED off", "led_off")],
    [("Test speaker", "test_speaker"), ("Show focus status", "show_focus")],
]

# The table keeps this many of the latest commands
HISTORY_LIMIT = 50


class RobotPage:

    def __init__(self, link=None):
        self.link = link or RobotLink()
        self.sender = Sender(self.link)
        self.widget, layout = create_page()
        self.history = []
        # command -> button
        self.buttons = {}

        top = QHBoxLayout()
        top.setSpacing(16)
        layout.addLayout(top)

        # Status
        card, box = create_card("Status")
        self.robot_label = plain_label()
        self.backend_label = plain_label("AI Backend: Offline")
        self.battery_bar = QProgressBar()
        self.battery_bar.setObjectName("battery")
        self.battery_bar.setRange(0, 100)
        self.mode_label = plain_label()
        box.addWidget(self.robot_label)
        box.addWidget(self.backend_label)
        box.addWidget(plain_label("Battery", "hint"))
        box.addWidget(self.battery_bar)
        box.addWidget(self.mode_label)

        row = QHBoxLayout()
        self.mode_box = QComboBox()
        self.mode_box.addItems(MODES)
        mode_button = button("Set mode")
        mode_button.clicked.connect(
            lambda: self.send(
                f"Mode: {self.mode_box.currentText()}",
                "mode", self.mode_box.currentText()
            )
        )
        row.addWidget(self.mode_box, 1)
        row.addWidget(mode_button)
        box.addLayout(row)
        box.addStretch()
        top.addWidget(card, 1)

        # Manual control
        card, box = create_card("Manual control")

        for pair in CONTROLS:
            row = QHBoxLayout()

            for text, command in pair:
                item = button(text)
                item.clicked.connect(
                    lambda checked=False, t=text, c=command: self.send(t, c)
                )
                self.buttons[command] = item
                row.addWidget(item)

            box.addLayout(row)

        row = QHBoxLayout()
        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText("Text for the robot screen")
        self.text_edit.setMaxLength(60)
        self.text_edit.returnPressed.connect(self.show_text)
        show_button = button("Show", "primary")
        show_button.clicked.connect(self.show_text)
        row.addWidget(self.text_edit, 1)
        row.addWidget(show_button)
        box.addLayout(row)
        box.addStretch()
        top.addWidget(card, 1)

        # Commands
        card, box = create_card("Commands")
        self.table = create_table(["Command", "Time", "Result"])
        box.addWidget(self.table)
        layout.addWidget(card, 1)

        self.show_status()

    def show_status(self):
        link = self.link
        self.robot_label.setText(
            "Robot: " + ("Connected" if link.connected else "Not connected")
        )

        if link.battery is None:
            self.battery_bar.setValue(0)
            self.battery_bar.setFormat("Unknown")
        else:
            self.battery_bar.setValue(link.battery)
            self.battery_bar.setFormat("%p%")

        self.mode_label.setText(f"Mode: {link.mode or 'Unknown'}")

    def show_text(self):
        text = self.text_edit.text().strip()

        if not text:
            return

        def sent(ok, message):
            # Keep the text if it was not sent, or if it was changed since
            if ok and self.text_edit.text().strip() == text:
                self.text_edit.clear()

        self.send(f"Screen: {text}", "show_text", text, sent)

    def send(self, label, command, value="", on_done=None):
        """Returns at once. The table shows the result when it arrives."""

        entry = [label, datetime.now().strftime("%H:%M:%S"), "Sending..."]
        self.history = [entry] + self.history
        del self.history[HISTORY_LIMIT:]
        self.show_history()

        def finished(ok, message):
            entry[2] = message
            self.show_history()
            self.show_status()

            if on_done is not None:
                on_done(ok, message)

        self.sender.send(command, value, finished)

    def show_history(self):
        fill_table(
            self.table, [(index, list(row))
                         for index, row in enumerate(self.history)]
        )

    def set_connection(self, connected):
        self.backend_label.setText(
            "AI Backend: " + ("Connected" if connected else "Offline")
        )
