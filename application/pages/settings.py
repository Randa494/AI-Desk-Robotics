from PySide6.QtCore import QTime
from PySide6.QtWidgets import (
    QCheckBox, QDoubleSpinBox, QFormLayout, QHBoxLayout,
    QScrollArea, QSpinBox, QTimeEdit, QVBoxLayout, QWidget, QFrame
)

from application.data_store import DEFAULT_SETTINGS
from application.widgets import button, create_card, create_page, plain_label


def spin(minimum, maximum, step=1, decimals=None):
    box = QSpinBox() if decimals is None else QDoubleSpinBox()

    if decimals is not None:
        box.setDecimals(decimals)

    box.setRange(minimum, maximum)
    box.setSingleStep(step)
    return box


class SettingsPage:

    def __init__(self, store):
        self.store = store
        self.widget, layout = create_page()

        # key -> input widget
        self.inputs = {
            "camera_id": spin(0, 10),
            "mirror_preview": QCheckBox("Show the camera like a mirror"),
            "show_overlay": QCheckBox("Draw debug numbers on the camera"),
            "alerts_enabled": QCheckBox("Show notifications"),
            "alert_sound": QCheckBox("Play a sound for reminders"),
            "distraction_alert": QCheckBox("Notify when distracted"),
            "task_reminder": QCheckBox("Remind me about unfinished tasks"),
            "task_reminder_time": QTimeEdit(),
            "yaw_threshold": spin(5, 60),
            "pitch_threshold": spin(5, 60),
            "gaze_threshold": spin(0.02, 0.5, 0.01, 2),
            "distraction_seconds": spin(0.5, 60, 0.5, 1),
            "away_seconds": spin(0.5, 60, 0.5, 1),
        }

        groups = [
            ("Camera", [
                ("Camera number", "camera_id"), ("", "mirror_preview"),
                ("", "show_overlay")
            ]),
            ("Alerts", [
                ("", "alerts_enabled"), ("", "alert_sound"),
                ("", "distraction_alert"), ("", "task_reminder"),
                ("Task reminder time", "task_reminder_time")
            ]),
            ("Focus Detection", [
                ("Head turn limit (degrees)", "yaw_threshold"),
                ("Head down limit (degrees)", "pitch_threshold"),
                ("Eye movement limit", "gaze_threshold"),
                ("Seconds before Distracted", "distraction_seconds"),
                ("Seconds before Away", "away_seconds"),
            ]),
        ]

        self.inputs["task_reminder_time"].setDisplayFormat("HH:mm")

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(16)

        for title, rows in groups:
            card, box = create_card(title)
            card.setMaximumWidth(720)
            form = QFormLayout()
            form.setVerticalSpacing(10)
            form.setHorizontalSpacing(24)
            form.setFieldGrowthPolicy(
                QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint
            )

            for text, key in rows:
                widget = self.inputs[key]

                if isinstance(widget, QCheckBox):
                    form.addRow(widget)
                else:
                    widget.setMinimumWidth(160)
                    form.addRow(text, widget)

            box.addLayout(form)
            body_layout.addWidget(card)

        body_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(body)
        layout.addWidget(scroll, 1)

        buttons = QHBoxLayout()
        save_button = button("Save", "primary")
        defaults_button = button("Restore defaults")
        save_button.clicked.connect(self.save)
        defaults_button.clicked.connect(
            lambda: self.show_values(DEFAULT_SETTINGS)
        )
        buttons.addWidget(save_button)
        buttons.addWidget(defaults_button)
        self.test_button = button("Test reminder sound")
        buttons.addWidget(self.test_button)
        self.message = plain_label("", "hint")
        buttons.addWidget(self.message, 1)
        layout.addLayout(buttons)

        self.show_values(store.settings)

    def show_values(self, values):
        for key, widget in self.inputs.items():
            if isinstance(widget, QCheckBox):
                widget.setChecked(bool(values[key]))
            elif isinstance(widget, QTimeEdit):
                widget.setTime(QTime.fromString(values[key], "HH:mm"))
            else:
                widget.setValue(values[key])

    def save(self):
        values = {}

        for key, widget in self.inputs.items():
            if isinstance(widget, QCheckBox):
                values[key] = widget.isChecked()
            elif isinstance(widget, QTimeEdit):
                values[key] = widget.time().toString("HH:mm")
            else:
                values[key] = widget.value()

        # A new time counts again today
        if any(values[key] != self.store.settings[key]
               for key in ("task_reminder", "task_reminder_time")):
            values["task_reminded_on"] = ""
            values["task_snooze_until"] = ""

        self.store.save_settings(values)
        self.message.setText(
            "Saved. Camera and detection changes apply the next "
            "time monitoring starts."
        )
