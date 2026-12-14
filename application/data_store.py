"""Local SQLite storage: appointments, reminders, settings and focus history.

No Qt here, so other parts of the system (e.g. voice commands) can use it too.
Use one DataStore from one thread.
"""

import json
import os
import sqlite3
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path


DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "app.db"

TIME_FORMAT = "%Y-%m-%dT%H:%M"
LOG_TIME_FORMAT = "%Y-%m-%dT%H:%M:%S"

PRIORITIES = ("High", "Medium", "Low")

# Statuses that count in the statistics. CALIBRATING and STOPPED end a period.
FOCUS_STATES = ("FOCUSED", "DISTRACTED", "AWAY")

DEFAULT_SETTINGS = {
    "camera_id": 0,
    "mirror_preview": True,
    "show_overlay": False,
    "alerts_enabled": True,
    "alert_sound": True,
    "distraction_alert": True,
    "task_reminder": True,
    "task_reminder_time": "18:00",
    # Set by the application, not shown in Settings
    "task_reminded_on": "",
    "task_snooze_until": "",
    "yaw_threshold": 20,
    "pitch_threshold": 15,
    "gaze_threshold": 0.12,
    "distraction_seconds": 3.0,
    "away_seconds": 3.0,
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS appointments (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    priority TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reminders (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    "when" TEXT NOT NULL,
    notified INTEGER NOT NULL DEFAULT 0,
    stopped INTEGER NOT NULL DEFAULT 0,
    description TEXT NOT NULL DEFAULT '',
    appointment_id TEXT,
    minutes_before INTEGER NOT NULL DEFAULT 0,
    task_id TEXT
);
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    day TEXT NOT NULL,
    done_on TEXT
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS focus_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session TEXT NOT NULL,
    status TEXT NOT NULL,
    at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS focus_log_session ON focus_log (session, id);
"""


# Columns added after the first database version
NEW_REMINDER_COLUMNS = {
    "description": "TEXT NOT NULL DEFAULT ''",
    "appointment_id": "TEXT",
    "minutes_before": "INTEGER NOT NULL DEFAULT 0",
    "task_id": "TEXT",
}


def parse_time(text):
    return datetime.strptime(text, TIME_FORMAT)


def time_before(start, minutes):
    return (parse_time(start) - timedelta(minutes=minutes)).strftime(
        TIME_FORMAT
    )


class DataStore:

    def __init__(self, path=DEFAULT_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.load_warning = None

        try:
            self._open()
        except sqlite3.DatabaseError as error:
            # Keep the unreadable file instead of overwriting it
            self.db.close()
            broken = self.path.with_name(
                f"{self.path.stem}.broken-{datetime.now():%Y%m%d-%H%M%S}.db"
            )
            os.replace(self.path, broken)
            self.load_warning = (
                f"Saved data could not be read ({error}). "
                f"It was kept as {broken.name}."
            )
            self._open()

        self._import_old_json()

        self.settings = dict(DEFAULT_SETTINGS)

        for row in self.db.execute("SELECT key, value FROM settings"):
            if row["key"] in DEFAULT_SETTINGS:
                self.settings[row["key"]] = json.loads(row["value"])

    def _open(self):
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self._add_missing_columns()

    def _add_missing_columns(self):
        existing = {
            row["name"]
            for row in self.db.execute("PRAGMA table_info(reminders)")
        }

        with self.db:
            for name, definition in NEW_REMINDER_COLUMNS.items():
                if name not in existing:
                    self.db.execute(
                        f"ALTER TABLE reminders ADD COLUMN {name} {definition}"
                    )

    def _import_old_json(self):
        """Move data saved by the earlier JSON version into the database."""

        old = self.path.with_name("app_data.json")

        if not old.exists():
            return

        try:
            data = json.loads(old.read_text(encoding="utf-8"))

            with self.db:
                for item in data.get("appointments", []):
                    self.db.execute(
                        "INSERT OR IGNORE INTO appointments "
                        "VALUES (?, ?, '', ?, ?, ?)",
                        (item["id"], item["title"], item["when"],
                         item["when"], item["priority"])
                    )

                for item in data.get("reminders", []):
                    self.db.execute(
                        "INSERT OR IGNORE INTO reminders "
                        '(id, title, "when", notified) VALUES (?, ?, ?, ?)',
                        (item["id"], item["title"], item["when"],
                         int(item["notified"]))
                    )

                for key, value in data.get("settings", {}).items():
                    self.db.execute(
                        "INSERT OR IGNORE INTO settings VALUES (?, ?)",
                        (key, json.dumps(value))
                    )

        except (OSError, ValueError, KeyError, TypeError) as error:
            self.load_warning = f"Old saved data was not imported: {error}"
            return

        os.replace(old, old.with_suffix(".imported.json"))

    def close(self):
        self.db.close()

    def _rows(self, query, parameters=()):
        return [dict(row) for row in self.db.execute(query, parameters)]

    def _change(self, query, parameters):
        with self.db:
            self.db.execute(query, parameters)

    # ---------- settings ----------

    def save_settings(self, values):
        self.settings.update(values)

        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO settings VALUES (?, ?)",
                [(key, json.dumps(value)) for key, value in values.items()]
            )

    # ---------- appointments ----------

    def add_appointment(self, title, description, start, end, priority):
        item_id = str(uuid.uuid4())
        self._change(
            "INSERT INTO appointments VALUES (?, ?, ?, ?, ?, ?)",
            (item_id, title, description, start, end, priority)
        )
        return item_id

    def update_appointment(self, item_id, title, description, start, end,
                           priority):
        old = self.appointment(item_id)
        self._change(
            "UPDATE appointments SET title = ?, description = ?, start = ?, "
            "end = ?, priority = ? WHERE id = ?",
            (title, description, start, end, priority, item_id)
        )

        # Linked reminders follow the appointment when it moves
        if old is not None and old["start"] != start:
            for reminder in self._linked_reminders(item_id):
                self._change(
                    'UPDATE reminders SET "when" = ?, notified = 0 '
                    "WHERE id = ?",
                    (time_before(start, reminder["minutes_before"]),
                     reminder["id"])
                )

    def delete_appointment(self, item_id):
        """Also deletes the reminders linked to it."""

        with self.db:
            self.db.execute(
                "DELETE FROM reminders WHERE appointment_id = ?", (item_id,)
            )
            self.db.execute(
                "DELETE FROM appointments WHERE id = ?", (item_id,)
            )

    def appointment(self, item_id):
        rows = self._rows(
            "SELECT * FROM appointments WHERE id = ?", (item_id,)
        )
        return rows[0] if rows else None

    def appointments(self):
        items = self._rows("SELECT * FROM appointments")

        return sorted(
            items,
            key=lambda i: (i["start"], PRIORITIES.index(i["priority"]))
        )

    def appointments_for(self, view, today=None):
        """view: "today", "week" (next 7 days) or "all". Sorted by start."""

        today = today or date.today()

        last_day = {
            "today": today,
            "week": today + timedelta(days=6),
        }.get(view)

        return [
            item for item in self.appointments()
            if last_day is None
            or today <= parse_time(item["start"]).date() <= last_day
        ]

    def upcoming_appointments(self, limit=5, now=None):
        """Appointments that have not ended yet."""

        now = now or datetime.now()

        return [
            item for item in self.appointments()
            if parse_time(item["end"]) >= now
        ][:limit]

    # ---------- reminders ----------

    def _reminder_time(self, when, appointment_id, minutes_before):
        """A linked reminder takes its time from the appointment."""

        if appointment_id is None:
            return when

        return time_before(
            self.appointment(appointment_id)["start"], minutes_before
        )

    def _linked_reminders(self, appointment_id):
        return self._rows(
            "SELECT * FROM reminders WHERE appointment_id = ?",
            (appointment_id,)
        )

    def add_reminder(self, title, when, description="", appointment_id=None,
                     minutes_before=0):
        item_id = str(uuid.uuid4())
        when = self._reminder_time(when, appointment_id, minutes_before)
        self._change(
            'INSERT INTO reminders (id, title, "when", description, '
            "appointment_id, minutes_before) VALUES (?, ?, ?, ?, ?, ?)",
            (item_id, title, when, description, appointment_id,
             minutes_before)
        )
        return item_id

    def update_reminder(self, item_id, title, when, description="",
                        appointment_id=None, minutes_before=0):
        when = self._reminder_time(when, appointment_id, minutes_before)
        # An edited reminder should fire again
        self._change(
            'UPDATE reminders SET title = ?, "when" = ?, description = ?, '
            "appointment_id = ?, minutes_before = ?, notified = 0, "
            "stopped = 0 WHERE id = ?",
            (title, when, description, appointment_id, minutes_before,
             item_id)
        )

    def snooze_reminder(self, item_id, minutes, now=None):
        """Show the reminder again after at least this many minutes."""

        later = (now or datetime.now()) + timedelta(minutes=minutes, seconds=59)
        self._change(
            'UPDATE reminders SET "when" = ?, notified = 0, stopped = 0 '
            "WHERE id = ?",
            (later.strftime(TIME_FORMAT), item_id)
        )

    def set_reminder_stopped(self, item_id, stopped):
        self._change(
            "UPDATE reminders SET stopped = ? WHERE id = ?",
            (int(stopped), item_id)
        )

    def delete_reminder(self, item_id):
        self._change("DELETE FROM reminders WHERE id = ?", (item_id,))

    def reminders(self):
        return self._rows('SELECT * FROM reminders ORDER BY "when"')

    def upcoming_reminders(self, limit=5):
        return [
            item for item in self.reminders()
            if not item["notified"] and not item["stopped"]
        ][:limit]

    def take_due_reminders(self, now=None):
        """Return reminders that are due and not yet shown, and mark them."""

        now = now or datetime.now()

        due = [
            item for item in self.reminders()
            if not item["notified"] and not item["stopped"]
            and parse_time(item["when"]) <= now
        ]

        with self.db:
            self.db.executemany(
                "UPDATE reminders SET notified = 1 WHERE id = ?",
                [(item["id"],) for item in due]
            )

        return due

    # ---------- tasks ----------
    # day and done_on are "YYYY-MM-DD"; done_on is NULL until finished

    def add_task(self, title, day):
        item_id = str(uuid.uuid4())
        self._change(
            "INSERT INTO tasks (id, title, day) VALUES (?, ?, ?)",
            (item_id, title, day)
        )
        return item_id

    def rename_task(self, item_id, title):
        with self.db:
            self.db.execute(
                "UPDATE tasks SET title = ? WHERE id = ?", (title, item_id)
            )
            self.db.execute(
                "UPDATE reminders SET title = ? WHERE task_id = ?",
                (title, item_id)
            )

    def set_task_reminder(self, task_id, when):
        """Give a task its own reminder time, or remove it with when=None."""

        task = next(t for t in self.tasks() if t["id"] == task_id)

        with self.db:
            self.db.execute(
                "DELETE FROM reminders WHERE task_id = ?", (task_id,)
            )

            if when is not None:
                self.db.execute(
                    'INSERT INTO reminders (id, title, "when", task_id, '
                    "stopped) VALUES (?, ?, ?, ?, ?)",
                    (str(uuid.uuid4()), task["title"], when, task_id,
                     int(task["done_on"] is not None))
                )

    def task_reminders(self):
        """task id -> its reminder."""

        return {
            item["task_id"]: item
            for item in self.reminders() if item["task_id"]
        }

    def set_task_done(self, item_id, done, today=None):
        finished = (today or date.today()).isoformat() if done else None
        with self.db:
            self.db.execute(
                "UPDATE tasks SET done_on = ? WHERE id = ?",
                (finished, item_id)
            )
            # A finished task does not ring
            self.db.execute(
                "UPDATE reminders SET stopped = ? WHERE task_id = ?",
                (int(done), item_id)
            )

    def delete_task(self, item_id):
        with self.db:
            self.db.execute(
                "DELETE FROM reminders WHERE task_id = ?", (item_id,)
            )
            self.db.execute("DELETE FROM tasks WHERE id = ?", (item_id,))

    def tasks(self):
        return self._rows("SELECT * FROM tasks ORDER BY day, rowid")

    def tasks_for_today(self, today=None):
        """Today's tasks, plus older ones still open or finished today."""

        today = (today or date.today()).isoformat()

        return [
            task for task in self.tasks()
            if task["day"] == today
            or (task["day"] < today and task["done_on"] in (None, today))
        ]

    def take_due_task_reminder(self, now=None):
        """Unfinished tasks to remind about now: once a day at the chosen
        time, and again after a snooze."""

        if not self.settings["task_reminder"]:
            return []

        now = now or datetime.now()
        today = now.date().isoformat()
        snooze = self.settings["task_snooze_until"]
        snooze_over = bool(snooze) and parse_time(snooze) <= now
        first_time = (
            self.settings["task_reminded_on"] != today
            and now.strftime("%H:%M") >= self.settings["task_reminder_time"]
        )

        if not (first_time or snooze_over):
            return []

        changes = {"task_snooze_until": ""}

        if first_time:
            changes["task_reminded_on"] = today

        self.save_settings(changes)

        return [
            task for task in self.tasks_for_today(now.date())
            if task["done_on"] is None
        ]

    def snooze_task_reminder(self, minutes, now=None):
        later = (now or datetime.now()) + timedelta(minutes=minutes, seconds=59)
        self.save_settings(
            {"task_snooze_until": later.strftime(TIME_FORMAT)}
        )

    # ---------- focus history ----------

    def sessions_on(self, day):
        """Number of monitoring runs that recorded a status on this day."""

        return self.db.execute(
            "SELECT COUNT(DISTINCT session) FROM focus_log "
            "WHERE status IN (?, ?, ?) AND at LIKE ?",
            (*FOCUS_STATES, f"{day.isoformat()}%")
        ).fetchone()[0]

    def log_status(self, session, status, now=None):
        """Record a status change. Repeats of the last status are ignored."""

        last = self.db.execute(
            "SELECT status FROM focus_log WHERE session = ? "
            "ORDER BY id DESC LIMIT 1", (session,)
        ).fetchone()

        if last is not None and last["status"] == status:
            return False

        now = now or datetime.now()
        self._change(
            "INSERT INTO focus_log (session, status, at) VALUES (?, ?, ?)",
            (session, status, now.strftime(LOG_TIME_FORMAT))
        )
        return True

    def recent_focus_log(self, limit=100):
        return self._rows(
            "SELECT status, at FROM focus_log WHERE status IN (?, ?, ?) "
            "ORDER BY id DESC LIMIT ?", (*FOCUS_STATES, limit)
        )

    def focus_periods(self, day, running_session=None, now=None):
        """(status, start, end) periods on one day, in time order."""

        now = now or datetime.now()
        day_start = datetime.combine(day, datetime.min.time())
        day_end = day_start + timedelta(days=1)

        rows = self._rows(
            "SELECT session, status, at FROM focus_log WHERE session IN "
            "(SELECT session FROM focus_log WHERE at >= ? AND at < ?) "
            "OR session = ? ORDER BY session, id",
            ((day_start - timedelta(days=1)).strftime(LOG_TIME_FORMAT),
             day_end.strftime(LOG_TIME_FORMAT), running_session)
        )

        periods = []

        for row, following in zip(rows, rows[1:] + [None]):
            if row["status"] not in FOCUS_STATES:
                continue

            start = datetime.strptime(row["at"], LOG_TIME_FORMAT)

            if following and following["session"] == row["session"]:
                end = datetime.strptime(following["at"], LOG_TIME_FORMAT)
            elif row["session"] == running_session:
                end = now
            else:
                # The application closed unexpectedly: length unknown
                continue

            start, end = max(start, day_start), min(end, day_end)

            if end > start:
                periods.append((row["status"], start, end))

        return sorted(periods, key=lambda period: period[1])

    def focus_summary(self, day, running_session=None, now=None):
        """Seconds per status, number of distractions and focus percentage."""

        periods = self.focus_periods(day, running_session, now)
        seconds = {status: 0 for status in FOCUS_STATES}

        for status, start, end in periods:
            seconds[status] += (end - start).total_seconds()

        at_desk = seconds["FOCUSED"] + seconds["DISTRACTED"]

        return {
            "seconds": seconds,
            "distractions": sum(p[0] == "DISTRACTED" for p in periods),
            # Share of the time at the desk; time away is not counted
            "focus_percent":
                round(100 * seconds["FOCUSED"] / at_desk) if at_desk else None,
        }
