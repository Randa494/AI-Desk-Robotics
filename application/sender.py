"""Sends commands to a device (robot, smart home) in the background, one at a
time and in order, so a device that is switched off never freezes the window.

The link needs a send(first, second) method that returns (ok, message)."""

import queue
import threading

from PySide6.QtCore import QObject, Signal, Slot


class Sender(QObject):

    # (callback, ok, message), delivered on the user interface thread
    _finished = Signal(object, bool, str)

    def __init__(self, link):
        super().__init__()
        self.link = link
        self._jobs = queue.Queue()
        self._finished.connect(self._deliver)
        threading.Thread(target=self._run, daemon=True).start()

    def send(self, first, second, on_done):
        """Returns at once; on_done(ok, message) is called later."""

        self._jobs.put((first, second, on_done))

    def _run(self):
        while True:
            first, second, on_done = self._jobs.get()

            try:
                ok, message = self.link.send(first, second)
            except Exception as error:
                ok, message = False, f"Could not send: {error}"

            try:
                self._finished.emit(on_done, ok, message)
            except RuntimeError:
                return      # the application is closing

    @Slot(object, bool, str)
    def _deliver(self, on_done, ok, message):
        on_done(ok, message)
