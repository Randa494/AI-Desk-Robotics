"""Daily tasks: things to finish on a day, each with an optional reminder."""

from datetime import date, datetime

from PySide6.QtCore import QDate, Qt, QTime
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QHBoxLayout,
    QInputDialog, QLineEdit, QMessageBox, QTimeEdit, QVBoxLayout
)

from application.widgets import (
    button, create_page, create_table, fill_table, plain_label, selected_id
)
from application.data_store import TIME_FORMAT, parse_time


PASSED = "This time has passed. Choose a later time."


def reminder_inputs(when=None):
    """Checkbox and time box; the time box works only when ticked."""

    check = QCheckBox("Remind me at")
    time_edit = QTimeEdit(QTime.currentTime().addSecs(3600))
    time_edit.setDisplayFormat("HH:mm")

    if when is not None:
        check.setChecked(True)
        time_edit.setTime(QTime.fromString(when.strftime("%H:%M"), "HH:mm"))

    time_edit.setEnabled(check.isChecked())
    check.toggled.connect(time_edit.setEnabled)
    return check, time_edit


def reminder_time(day, time_edit):
    """The reminder as text, or None if that moment has already passed."""

    # A late task is reminded today
    day = max(day, date.today().isoformat())
    when = f"{day}T{time_edit.time().toString('HH:mm')}"

    if when <= datetime.now().strftime(TIME_FORMAT):
        return None

    return when


class TaskReminderDialog(QDialog):

    def __init__(self, task, when, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Task reminder")
        self.setMinimumWidth(340)
        self.day = task["day"]
        self.when = None

        layout = QVBoxLayout(self)
        layout.addWidget(plain_label(task["title"], "status_value"))
        row = QHBoxLayout()
        self.check, self.time_edit = reminder_inputs(when)
        row.addWidget(self.check)
        row.addWidget(self.time_edit, 1)
        layout.addLayout(row)
        self.message = plain_label("", "hint")
        layout.addWidget(self.message)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def accept(self):
        self.when = None

        if self.check.isChecked():
            self.when = reminder_time(self.day, self.time_edit)

            if self.when is None:
                self.message.setText(PASSED)
                return

        super().accept()


class TasksPage:

    def __init__(self, store, on_change):
        self.store = store
        self.on_change = on_change
        self.widget, layout = create_page()

        # New task
        row = QHBoxLayout()
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("What do you want to finish?")
        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        # Tasks cannot be added to a day that has passed
        self.date_edit.setMinimumDate(QDate.currentDate())
        add_button = button("Add task", "primary")
        add_button.clicked.connect(self.add)
        self.title_edit.returnPressed.connect(self.add)
        row.addWidget(self.title_edit, 1)
        row.addWidget(self.date_edit)
        self.remind_check, self.remind_time = reminder_inputs()
        row.addWidget(self.remind_check)
        row.addWidget(self.remind_time)
        row.addWidget(add_button)
        layout.addLayout(row)

        toolbar = QHBoxLayout()
        edit_button = button("Rename")
        delete_button = button("Delete", "danger")
        time_button = button("Reminder time")
        time_button.clicked.connect(self.change_reminder)
        edit_button.clicked.connect(self.rename)
        delete_button.clicked.connect(self.delete)
        toolbar.addWidget(time_button)
        toolbar.addWidget(edit_button)
        toolbar.addWidget(delete_button)
        toolbar.addStretch()
        self.view_box = QComboBox()
        self.view_box.addItem("Today", "today")
        self.view_box.addItem("All", "all")
        self.view_box.currentIndexChanged.connect(lambda index: self.refresh())
        toolbar.addWidget(self.view_box)
        layout.addLayout(toolbar)

        self.table = create_table(["Task", "Day", "Reminder", "State"])
        self.table.itemChanged.connect(self.check_changed)
        layout.addWidget(self.table, 1)

        self.hint = plain_label("", "hint")
        layout.addWidget(self.hint)

        self.refresh()

    def add(self):
        title = self.title_edit.text().strip()

        if not title:
            self.hint.setText("Write the task first.")
            return

        today = QDate.currentDate()
        # The application may have been open since yesterday
        self.date_edit.setMinimumDate(today)
        day = self.date_edit.date().toString("yyyy-MM-dd")
        when = None

        if self.remind_check.isChecked():
            when = reminder_time(day, self.remind_time)

            if when is None:
                self.hint.setText(PASSED)
                return

        task_id = self.store.add_task(title, day)

        if when is not None:
            self.store.set_task_reminder(task_id, when)

        self.remind_check.setChecked(False)
        self.title_edit.clear()
        self.on_change()

    def change_reminder(self):
        item_id = selected_id(self.table)

        if item_id is None:
            self.hint.setText("Choose a task first.")
            return

        task = next(t for t in self.store.tasks() if t["id"] == item_id)

        if task["done_on"]:
            self.hint.setText("This task is already done.")
            return

        current = self.store.task_reminders().get(item_id)
        dialog = TaskReminderDialog(
            task, current and parse_time(current["when"]), self.widget
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.store.set_task_reminder(item_id, dialog.when)
            self.on_change()

    def rename(self):
        item_id = selected_id(self.table)

        if item_id is None:
            return

        task = next(t for t in self.store.tasks() if t["id"] == item_id)
        title, accepted = QInputDialog.getText(
            self.widget, "Rename task", "Task",
            QLineEdit.EchoMode.Normal, task["title"]
        )

        if accepted and title.strip():
            self.store.rename_task(item_id, title.strip())
            self.on_change()

    def delete(self):
        item_id = selected_id(self.table)

        if item_id is None:
            return

        answer = QMessageBox.question(
            self.widget, "Delete", "Delete this task?"
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.store.delete_task(item_id)
            self.on_change()

    def check_changed(self, cell):
        if cell.column() != 0:
            return

        done = cell.checkState() == Qt.CheckState.Checked
        self.store.set_task_done(
            cell.data(Qt.ItemDataRole.UserRole), done
        )
        self.on_change()

    def refresh(self):
        today = date.today()

        tasks = (
            self.store.tasks_for_today()
            if self.view_box.currentData() == "today"
            else self.store.tasks()
        )

        def state(task):
            if task["done_on"]:
                return "Done"

            return "Late" if task["day"] < today.isoformat() else "To do"

        reminders = self.store.task_reminders()

        def reminder(task):
            item = reminders.get(task["id"])

            if item is None:
                return "-"

            when = parse_time(item["when"])

            if when.date().isoformat() == task["day"]:
                return when.strftime("%H:%M")

            return when.strftime("%Y-%m-%d %H:%M")

        # Filling the table must not count as the user ticking a box
        self.table.blockSignals(True)
        fill_table(self.table, [
            (task["id"], [
                task["title"], task["day"], reminder(task), state(task)
            ])
            for task in tasks
        ])

        for row, task in enumerate(tasks):
            self.table.item(row, 0).setCheckState(
                Qt.CheckState.Checked if task["done_on"]
                else Qt.CheckState.Unchecked
            )

        self.table.blockSignals(False)

        text = "Tick a task when you finish it. Unfinished tasks stay in Today."

        if self.store.settings["task_reminder"]:
            when = self.store.settings["task_reminder_time"]
            text += f" All unfinished tasks are reminded at {when}."

        self.hint.setText(text)
