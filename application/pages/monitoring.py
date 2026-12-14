from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QListWidget, QProgressBar, QSizePolicy, QVBoxLayout
)

from application.styles import INK, STATUS_COLORS
from application.widgets import (
    button, create_card, create_page, plain_label, set_status
)


LOG_LIMIT = 200


def add_to_log(log, text):
    log.insertItem(0, f"{datetime.now():%H:%M:%S}  {text}")

    while log.count() > LOG_LIMIT:
        log.takeItem(log.count() - 1)


class MonitoringPage:

    def __init__(self):
        self.widget, layout = create_page()

        content = QHBoxLayout()
        content.setSpacing(16)
        layout.addLayout(content, 1)

        # Camera
        card, box = create_card("Camera Preview", shadow=False)
        self.camera_label = QLabel("Camera will appear here")
        self.camera_label.setObjectName("camera_placeholder")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setMinimumSize(360, 270)
        # The label must not grow to fit each new frame
        self.camera_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored
        )
        box.addWidget(self.camera_label, 1)
        content.addWidget(card, 3)

        side = QVBoxLayout()
        side.setSpacing(16)
        content.addLayout(side, 2)

        card, box = create_card("Focus Status & Head / Gaze")
        self.focus_label = plain_label("Not Started", "status_value")
        box.addWidget(self.focus_label)
        self.calibration_bar = QProgressBar()
        self.calibration_bar.setObjectName("calibration")
        self.calibration_bar.setFormat("%v / %m")
        self.calibration_bar.hide()
        box.addWidget(self.calibration_bar)
        self.head_label = plain_label("Head: waiting for camera")
        box.addWidget(self.head_label)
        self.gaze_label = plain_label("Gaze: waiting for camera")
        box.addWidget(self.gaze_label)
        side.addWidget(card)

        card, box = create_card("Robot Messages & Alerts")
        self.message_log = QListWidget()
        self.message_log.setWordWrap(True)
        box.addWidget(self.message_log)
        side.addWidget(card, 1)

        card, box = create_card("Focus History")
        self.history_log = QListWidget()
        box.addWidget(self.history_log)
        side.addWidget(card, 1)

        controls = QHBoxLayout()
        self.start_button = button("Start monitoring", "primary")
        self.stop_button = button("Stop", "danger")
        self.recalibrate_button = button("Recalibrate")
        self.stop_button.setEnabled(False)
        self.recalibrate_button.setEnabled(False)

        for control in (
            self.start_button, self.stop_button, self.recalibrate_button
        ):
            controls.addWidget(control)

        controls.addStretch()
        layout.addLayout(controls)

    def set_running(self, running):
        self.start_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        self.recalibrate_button.setEnabled(running)

    def show_frame(self, image):
        self.camera_label.setPixmap(QPixmap.fromImage(image).scaled(
            self.camera_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        ))

    def show_analysis(self, result):
        set_status(self.focus_label, result["status"])

        if result["status"] == "CALIBRATING":
            self.focus_label.setText("CALIBRATING: look at the screen")

        self.show_calibration(result.get("calibration"))

        pose = result["pose"]
        gaze = result["gaze"]

        self.head_label.setText(
            f"Head: pitch {pose['pitch']:.0f}°, yaw {pose['yaw']:.0f}°, "
            f"roll {pose['roll']:.0f}°"
            if pose is not None else "Head: face not detected"
        )

        self.gaze_label.setText(
            f"Gaze: {gaze['horizontal_gaze']} / {gaze['vertical_gaze']}"
            if gaze is not None else "Gaze: not available"
        )

    def show_calibration(self, progress):
        """progress: (taken, needed), or None when calibration is done."""

        if progress is None:
            self.calibration_bar.hide()
            return

        taken, needed = progress
        self.calibration_bar.setRange(0, needed)
        self.calibration_bar.setValue(taken)
        self.calibration_bar.show()

    def show_error(self, message):
        self.camera_label.setText(f"Camera Error:\n{message}")
        self.add_message(f"Error: {message}")

    def show_stopped(self, keep_camera_text):
        if not keep_camera_text:
            self.camera_label.setText("Camera stopped")

        set_status(self.focus_label, "Not Started")
        self.calibration_bar.hide()
        self.head_label.setText("Head: waiting for camera")
        self.gaze_label.setText("Gaze: waiting for camera")

    def add_message(self, text):
        add_to_log(self.message_log, text)

    def add_history(self, status):
        add_to_log(self.history_log, status)
        self.color_history(status)

    def color_history(self, status):
        """Give the newest history line the colour of its status."""

        self.history_log.item(0).setForeground(
            QColor(STATUS_COLORS.get(status, INK))
        )
