"""Smart Home: switch the devices on and off."""

from PySide6.QtWidgets import QHBoxLayout

from application.sender import Sender
from application.widgets import button, create_card, create_page, plain_label
from smart_home.link import DEVICES, SmartHomeLink


class SmartHomePage:

    def __init__(self, link=None):
        self.link = link or SmartHomeLink()
        self.sender = Sender(self.link)
        self.widget, layout = create_page()
        # (device, on) -> button
        self.buttons = {}

        for device, label in DEVICES.items():
            card, box = create_card(label)
            row = QHBoxLayout()

            for text, on in (("On", True), ("Off", False)):
                item = button(text)
                item.clicked.connect(
                    lambda checked=False, d=device, s=on: self.send(d, s)
                )
                self.buttons[(device, on)] = item
                row.addWidget(item)

            row.addStretch()
            box.addLayout(row)
            layout.addWidget(card)

        self.message = plain_label("", "hint")
        layout.addWidget(self.message)
        layout.addStretch()

    def send(self, device, on, on_done=None):
        """Returns at once; also used by voice commands."""

        self.message.setText("Sending...")

        def finished(ok, message):
            self.message.setText(message)

            if on_done is not None:
                on_done(ok, message)

        self.sender.send(device, on, finished)
