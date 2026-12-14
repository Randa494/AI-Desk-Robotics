"""Schedule and Reminders pages: a table with add / edit / delete."""

from datetime import datetime, timedelta

from PySide6.QtCore import QDate, QTime
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QLineEdit, QMessageBox, QTimeEdit
)

from application.data_store import PRIORITIES, parse_time
from application.widgets import (
    button, create_page, create_table, fill_table, plain_label, selected_id
)


BEFORE_CHOICES = [
    ("At the start time", 0),
    ("5 minutes before", 5),
    ("10 minutes before", 10),
    ("15 minutes before", 15),
    ("30 minutes before", 30),
    ("1 hour before", 60),
    ("1 day before", 1440),
]


class ItemDialog(QDialog):
    """Add or edit an appointment (full=True) or a reminder."""

    def __init__(self, parent, title, item=None, full=False,
                 appointments=()):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(400)
        self.full = full
        # The start time before editing; None for a new item
        self.old_start = item["start"] if item and full else None

        form = QFormLayout(self)

        self.title_edit = QLineEdit(item["title"] if item else "")
        form.addRow("Title", self.title_edit)

        next_hour = datetime.now().replace(minute=0) + timedelta(hours=1)
        start = next_hour
        end = next_hour + timedelta(hours=1)

        if end.date() != start.date():
            end = start.replace(hour=23, minute=59)

        if item:
            start = parse_time(item["start" if full else "when"])
            end = parse_time(item["end"]) if full else end

        self.description_edit = QLineEdit(
            item["description"] if item else ""
        )
        form.addRow("Description", self.description_edit)

        if not full:
            self.appointment_box = QComboBox()
            self.appointment_box.addItem("None", None)

            for appointment in appointments:
                self.appointment_box.addItem(
                    f"{appointment['title']}  "
                    f"({parse_time(appointment['start']):%d %b %H:%M})",
                    appointment["id"]
                )

            self.starts = {
                a["id"]: parse_time(a["start"]) for a in appointments
            }

            self.before_box = QComboBox()

            for text, minutes in BEFORE_CHOICES:
                self.before_box.addItem(text, minutes)

            if item and item["appointment_id"]:
                self.appointment_box.setCurrentIndex(
                    self.appointment_box.findData(item["appointment_id"])
                )
                self.before_box.setCurrentIndex(
                    self.before_box.findData(item["minutes_before"])
                )

            form.addRow("Appointment", self.appointment_box)
            form.addRow("Remind me", self.before_box)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setDate(QDate(start.year, start.month, start.day))
        form.addRow("Date", self.date_edit)

        def time_edit(moment):
            edit = QTimeEdit(QTime(moment.hour, moment.minute))
            edit.setDisplayFormat("HH:mm")
            return edit

        self.start_edit = time_edit(start)
        form.addRow("Starts" if full else "Time", self.start_edit)

        if full:
            self.end_edit = time_edit(end)
            form.addRow("Ends", self.end_edit)

            self.priority_box = QComboBox()
            self.priority_box.addItems(PRIORITIES)
            self.priority_box.setCurrentText(
                item["priority"] if item else "Medium"
            )
            form.addRow("Priority", self.priority_box)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

        if not full:
            self.appointment_box.currentIndexChanged.connect(self.update_link)
            self.before_box.currentIndexChanged.connect(self.update_link)
            self.update_link()

    def update_link(self):
        """A linked reminder takes its date and time from the appointment."""

        appointment_id = self.appointment_box.currentData()
        linked = appointment_id is not None

        if linked:
            # Show when the reminder will actually appear
            when = self.starts[appointment_id] - timedelta(
                minutes=self.before_box.currentData()
            )
            self.date_edit.setDate(QDate(when.year, when.month, when.day))
            self.start_edit.setTime(QTime(when.hour, when.minute))

        self.before_box.setEnabled(linked)
        self.date_edit.setEnabled(not linked)
        self.start_edit.setEnabled(not linked)

    def accept(self):
        if not self.title_edit.text().strip():
            QMessageBox.warning(self, "Missing title", "Enter a title.")
            return

        if self.full and self.end_edit.time() <= self.start_edit.time():
            QMessageBox.warning(
                self, "Check the time",
                "The end time must be after the start time."
            )
            return

        problem = self.past_time_problem()

        if problem:
            QMessageBox.warning(self, "This time has passed", problem)
            return

        super().accept()

    def past_time_problem(self):
        """A message if the chosen time is already over, else None."""

        now = datetime.now().replace(second=0, microsecond=0)
        values = self.values()

        if self.full:
            start = values[2]

            # An appointment that already started can still be renamed
            if start != self.old_start and parse_time(start) < now:
                return "Choose a date and time that have not passed yet."

            return None

        appointment_id, minutes_before = values[3], values[4]

        if appointment_id is None:
            if parse_time(values[1]) < now:
                return "Choose a date and time that have not passed yet."

        elif (self.starts[appointment_id]
                - timedelta(minutes=minutes_before) < now):
            return (
                "That reminder time has already passed. Choose a shorter "
                "time before the appointment."
            )

        return None

    def values(self):
        day = self.date_edit.date().toString("yyyy-MM-dd")

        def moment(edit):
            return f"{day}T{edit.time().toString('HH:mm')}"

        title = self.title_edit.text().strip()

        if not self.full:
            appointment_id = self.appointment_box.currentData()

            return [
                title,
                moment(self.start_edit),
                self.description_edit.text().strip(),
                appointment_id,
                self.before_box.currentData() if appointment_id else 0,
            ]

        return [
            title,
            self.description_edit.text().strip(),
            moment(self.start_edit),
            moment(self.end_edit),
            self.priority_box.currentText(),
        ]


class PlannerPage:
    """Common layout. Subclasses say what the rows and actions are."""

    title = ""
    headers = []
    item_name = ""
    full = False

    def __init__(self, store, on_change):
        self.store = store
        self.on_change = on_change
        self.widget, layout = create_page()

        toolbar = QHBoxLayout()
        add_button = button("Add", "primary")
        edit_button = button("Edit")
        delete_button = button("Delete", "danger")

        add_button.clicked.connect(self.add)
        edit_button.clicked.connect(self.edit)
        delete_button.clicked.connect(self.delete)

        for control in (add_button, edit_button, delete_button):
            toolbar.addWidget(control)

        self.add_actions(toolbar)
        toolbar.addStretch()
        self.add_filters(toolbar)
        layout.addLayout(toolbar)

        self.table = create_table(self.headers)
        self.table.cellDoubleClicked.connect(lambda row, column: self.edit())
        layout.addWidget(self.table, 1)

        self.hint = plain_label("", "hint")
        layout.addWidget(self.hint)

        self.refresh()

    def add_filters(self, toolbar):
        pass

    def add_actions(self, toolbar):
        pass

    def linkable_appointments(self, item):
        return ()

    def delete_question(self):
        return f"Delete this {self.item_name}?"

    def open_dialog(self, item=None):
        action = "Edit" if item else "New"
        dialog = ItemDialog(
            self.widget, f"{action} {self.item_name}", item,
            self.full, self.linkable_appointments(item)
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:
            return dialog.values()

        return None

    def add(self):
        values = self.open_dialog()

        if values:
            self.create(*values)
            self.on_change()

    def edit(self):
        item_id = selected_id(self.table)

        if item_id is None:
            return

        item = next(i for i in self.items() if i["id"] == item_id)
        values = self.open_dialog(item)

        if values:
            self.update(item_id, *values)
            self.on_change()

    def delete(self):
        item_id = selected_id(self.table)

        if item_id is None:
            return

        answer = QMessageBox.question(
            self.widget, "Delete", self.delete_question()
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.remove(item_id)
            self.on_change()


class SchedulePage(PlannerPage):

    title = "Schedule"
    headers = ["Title", "Description", "Date", "Time", "Priority"]
    item_name = "appointment"
    full = True
    views = [("Today", "today"), ("Next 7 days", "week"), ("All", "all")]

    def add_filters(self, toolbar):
        self.view_box = QComboBox()

        for text, key in self.views:
            self.view_box.addItem(text, key)

        self.view_box.setCurrentIndex(1)
        self.view_box.currentIndexChanged.connect(lambda index: self.refresh())
        toolbar.addWidget(self.view_box)

    def items(self):
        return self.store.appointments()

    def create(self, *values):
        self.store.add_appointment(*values)

    def update(self, item_id, *values):
        self.store.update_appointment(item_id, *values)

    def remove(self, item_id):
        self.store.delete_appointment(item_id)

    def delete_question(self):
        return "Delete this appointment and any reminders linked to it?"

    def refresh(self):
        items = self.store.appointments_for(self.view_box.currentData())

        fill_table(self.table, [
            (item["id"], [
                item["title"],
                item["description"],
                f"{parse_time(item['start']):%a %d %b %Y}",
                f"{parse_time(item['start']):%H:%M} - "
                f"{parse_time(item['end']):%H:%M}",
                item["priority"],
            ])
            for item in items
        ])

        hidden = len(self.store.appointments()) - len(items)
        self.hint.setText(
            f"{hidden} more appointment(s) outside this view" if hidden else ""
        )


class RemindersPage(PlannerPage):

    title = "Reminders"
    headers = ["Reminder", "Description", "Date", "Time", "Linked to", "State"]
    item_name = "reminder"

    def add_actions(self, toolbar):
        stop_button = button("Stop / Resume")
        stop_button.clicked.connect(self.toggle_stopped)
        toolbar.addWidget(stop_button)

        snooze_button = button("Snooze 10 min")
        snooze_button.clicked.connect(self.snooze)
        toolbar.addWidget(snooze_button)

    def snooze(self):
        item_id = selected_id(self.table)

        if item_id is not None:
            self.store.snooze_reminder(item_id, 10)
            self.on_change()

    def linkable_appointments(self, item):
        """Appointments not over yet, and the one already linked."""

        linked = item["appointment_id"] if item else None
        now = datetime.now()

        return [
            a for a in self.store.appointments()
            if parse_time(a["end"]) >= now or a["id"] == linked
        ]

    def toggle_stopped(self):
        item_id = selected_id(self.table)

        if item_id is None:
            return

        item = next(i for i in self.items() if i["id"] == item_id)

        # Resuming an old reminder would make it pop up at once
        if (item["stopped"] and not item["notified"]
                and parse_time(item["when"]) < datetime.now()):
            QMessageBox.warning(
                self.widget, "This time has passed",
                "Use Edit to choose a new time for this reminder."
            )
            return

        self.store.set_reminder_stopped(item_id, not item["stopped"])
        self.on_change()

    def items(self):
        return self.store.reminders()

    def create(self, *values):
        self.store.add_reminder(*values)

    def update(self, item_id, *values):
        self.store.update_reminder(item_id, *values)

    def remove(self, item_id):
        self.store.delete_reminder(item_id)

    def refresh(self):
        now = datetime.now()

        def state(item):
            if item["stopped"]:
                return "Stopped"

            if item["notified"]:
                return "Done"

            return "Due" if parse_time(item["when"]) <= now else "Upcoming"

        # Active first, finished and stopped ones at the bottom
        items = sorted(
            self.items(),
            key=lambda item: bool(item["notified"] or item["stopped"])
        )

        names = {a["id"]: a["title"] for a in self.store.appointments()}

        fill_table(self.table, [
            (item["id"], [
                item["title"],
                item["description"],
                f"{parse_time(item['when']):%a %d %b %Y}",
                f"{parse_time(item['when']):%H:%M}",
                names.get(item["appointment_id"], ""),
                state(item),
            ])
            for item in items
        ])

        self.hint.setText(
            "Notifications appear only while the application is open."
        )
