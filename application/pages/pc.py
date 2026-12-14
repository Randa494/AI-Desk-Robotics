"""PC Control: buttons for the actions in pc_control."""

from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QMessageBox

from application.widgets import button, create_card, create_page, plain_label
from pc_control.actions import APPS, run


class PcPage:

    def __init__(self):
        self.widget, layout = create_page()
        # action or "action:value" -> button
        self.buttons = {}

        card, box = create_card("Open a website")
        row = QHBoxLayout()
        self.address = QLineEdit()
        self.address.setPlaceholderText("youtube.com")
        self.address.returnPressed.connect(self.open_website)
        open_button = button("Open", "primary")
        open_button.clicked.connect(self.open_website)
        row.addWidget(self.address, 1)
        row.addWidget(open_button)
        box.addLayout(row)
        layout.addWidget(card)

        self.add_group(layout, "Programs", [
            (label, "open_app", name) for name, (label, _) in APPS.items()
        ])
        self.add_group(layout, "Sound and music", [
            ("Volume down", "volume_down", ""),
            ("Volume up", "volume_up", ""),
            ("Mute", "mute", ""),
            ("Previous", "previous_track", ""),
            ("Play / pause", "play_pause", ""),
            ("Next", "next_track", ""),
        ])

        card, box = create_card("Computer")
        row = QHBoxLayout()
        lock_button = button("Lock screen", "danger")
        lock_button.clicked.connect(self.lock)
        self.buttons["lock"] = lock_button
        row.addWidget(lock_button)
        row.addStretch()
        box.addLayout(row)
        layout.addWidget(card)

        self.message = plain_label("", "hint")
        layout.addWidget(self.message)
        layout.addStretch()

    def add_group(self, layout, title, actions):
        card, box = create_card(title)
        row = QHBoxLayout()

        for text, action, value in actions:
            item = button(text)
            item.clicked.connect(
                lambda checked=False, a=action, v=value: self.do(a, v)
            )
            self.buttons[f"{action}:{value}" if value else action] = item
            row.addWidget(item)

        row.addStretch()
        box.addLayout(row)
        layout.addWidget(card)

    def do(self, action, value=""):
        ok, message = run(action, value)
        self.message.setText(message)
        return ok

    def open_website(self):
        if self.do("open_website", self.address.text()):
            self.address.clear()

    def lock(self):
        answer = QMessageBox.question(
            self.widget, "Lock screen", "Lock the computer now?"
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.do("lock")
