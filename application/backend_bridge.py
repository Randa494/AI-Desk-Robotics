"""Runs the AI backend connection for as long as the application is open.

BackendLink works on its own thread; the signals bring what it receives back
to the user interface thread.
"""

from PySide6.QtCore import QObject, Signal

import connections
from communication.backend_link import BackendLink


class BackendBridge(QObject):

    response_received = Signal(dict)
    connection_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.link = BackendLink(
            connections.SERVER_URL,
            on_response=self.response_received.emit,
            on_connection_change=self.connection_changed.emit
        )

    def start(self):
        self.link.start()

    def send_event(self, event):
        """Queued; does not block."""

        self.link.send_event(event)

    def stop(self):
        self.link.stop()
