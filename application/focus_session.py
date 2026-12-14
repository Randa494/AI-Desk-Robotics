"""Records the focus history of monitoring runs. No UI code here."""

import uuid
from datetime import date

from application.data_store import FOCUS_STATES


class FocusSession:

    def __init__(self, store):
        self.store = store
        # Identifies the current run; None while monitoring is off
        self.current = None

    def start(self):
        self.current = str(uuid.uuid4())

    def record(self, status):
        """Save status changes. Returns True for a new history entry.

        CHECKING is a short wait, not a change. CALIBRATING is saved so that
        the period before it ends, but it is not a history entry.
        """

        if self.current is None:
            return False

        if status not in FOCUS_STATES and status != "CALIBRATING":
            return False

        saved = self.store.log_status(self.current, status)
        return saved and status in FOCUS_STATES

    def end(self):
        if self.current is not None:
            self.store.log_status(self.current, "STOPPED")
            self.current = None

    def today(self):
        return self.store.focus_summary(date.today(), self.current)
