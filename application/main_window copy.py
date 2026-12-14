
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QPushButton
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap

from application.styles import APP_STYLE
from application.camera_worker import CameraWorker


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("AI Desk Robot")
        self.resize(1200, 750)

        self.setStyleSheet(APP_STYLE)

        self.camera_worker = None
        self.camera_failed = False

        self.setup_ui()

        self.start_button.clicked.connect(
            self.start_monitoring
        )

        self.stop_button.clicked.connect(
            self.stop_monitoring
        )

        self.stop_button.setEnabled(False)

    def create_panel(self, title):

        panel = QFrame()
        panel.setObjectName("panel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(18, 18, 18, 18)

        title_label = QLabel(title)
        title_label.setObjectName("panel_title")

        layout.addWidget(title_label)

        return panel, layout

    def setup_ui(self):

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(20)

        # Header
        header_layout = QHBoxLayout()

        title = QLabel("AI Desk Robot")
        title.setObjectName("title")

        subtitle = QLabel(
            "Your Personal AI Productivity Assistant"
        )
        subtitle.setObjectName("subtitle")

        header_text = QVBoxLayout()
        header_text.addWidget(title)
        header_text.addWidget(subtitle)

        header_layout.addLayout(header_text)
        header_layout.addStretch()

        self.backend_status = QLabel()
        self.set_backend_status(False)

        header_layout.addWidget(self.backend_status)

        main_layout.addLayout(header_layout)

        # Main content
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        # Camera panel
        camera_panel, camera_layout = self.create_panel(
            "Camera Preview"
        )

        self.camera_label = QLabel(
            "Camera will appear here"
        )

        self.camera_label.setObjectName(
            "camera_placeholder"
        )

        self.camera_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.camera_label.setMinimumSize(600, 380)

        camera_layout.addWidget(self.camera_label)

        content_layout.addWidget(camera_panel, 2)

        # Status panel
        status_panel, status_layout = self.create_panel(
            "User Monitoring"
        )

        self.focus_status = QLabel("Not Started")
        self.focus_status.setObjectName("status_value")

        status_layout.addWidget(QLabel("Focus Status"))
        status_layout.addWidget(self.focus_status)

        status_layout.addSpacing(20)

        status_layout.addWidget(QLabel("Head Pose"))

        self.head_pose_label = QLabel(
            "Waiting for camera..."
        )

        status_layout.addWidget(self.head_pose_label)

        status_layout.addSpacing(20)

        status_layout.addWidget(QLabel("Gaze Direction"))

        self.gaze_label = QLabel(
            "Waiting for camera..."
        )

        status_layout.addWidget(self.gaze_label)

        status_layout.addSpacing(20)

        status_layout.addWidget(QLabel("Robot Message"))

        self.robot_message = QLabel("No messages yet")
        self.robot_message.setWordWrap(True)
        # Server text is shown as plain text, never as HTML
        self.robot_message.setTextFormat(Qt.TextFormat.PlainText)

        status_layout.addWidget(self.robot_message)

        status_layout.addStretch()

        content_layout.addWidget(status_panel, 1)

        main_layout.addLayout(content_layout)

        # Controls
        controls_layout = QHBoxLayout()

        self.start_button = QPushButton(
            "Start Monitoring"
        )

        self.stop_button = QPushButton(
            "Stop Monitoring"
        )

        self.stop_button.setObjectName("stop_button")

        controls_layout.addWidget(self.start_button)
        controls_layout.addWidget(self.stop_button)
        controls_layout.addStretch()

        main_layout.addLayout(controls_layout)

    def start_monitoring(self):

        if self.camera_worker is not None:
            return

        self.camera_label.setText("Starting camera...")
        self.camera_failed = False

        self.camera_worker = CameraWorker()

        self.camera_worker.frame_ready.connect(
            self.update_camera_frame
        )

        self.camera_worker.analysis_ready.connect(
            self.update_analysis
        )

        self.camera_worker.error_occurred.connect(
            self.handle_camera_error
        )

        self.camera_worker.finished.connect(
            self.camera_finished
        )

        self.camera_worker.event_ready.connect(
            self.handle_event
        )

        self.camera_worker.connection_changed.connect(
            self.set_backend_status
        )

        self.camera_worker.response_received.connect(
            self.handle_response
        )

        self.camera_worker.start()

        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

    def update_camera_frame(self, image):

        pixmap = QPixmap.fromImage(image)

        scaled_pixmap = pixmap.scaled(
            self.camera_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.camera_label.setPixmap(scaled_pixmap)

    def update_analysis(self, result):

        # Update focus status
        status = result["status"]

        self.focus_status.setText(status)

        # Update head pose
        pose = result["pose"]

        if pose is not None:

            self.head_pose_label.setText(
                f"Pitch: {pose['pitch']:.1f}°\n"
                f"Yaw: {pose['yaw']:.1f}°\n"
                f"Roll: {pose['roll']:.1f}°"
            )

        else:
            self.head_pose_label.setText(
                "Face not detected"
            )

        # Update gaze direction
        gaze = result["gaze"]

        if gaze is not None:

            self.gaze_label.setText(
                f"Horizontal: {gaze['horizontal_gaze']}\n"
                f"Vertical: {gaze['vertical_gaze']}"
            )

        else:
            self.gaze_label.setText(
                "Not available"
            )

    def stop_monitoring(self):

        if self.camera_worker is not None:

            self.camera_worker.requestInterruption()

            self.stop_button.setEnabled(False)

    def set_backend_status(self, connected):

        if connected:
            text, color = "● AI Backend Connected", "#4ADE80"
        else:
            text, color = "● AI Backend Offline", "#F87171"

        self.backend_status.setText(text)
        self.backend_status.setStyleSheet(
            f"color: {color}; font-weight: bold;"
        )

    def handle_response(self, response):

        self.robot_message.setText(response["data"]["message"])

    def handle_camera_error(self, message):

        self.camera_failed = True
        self.camera_label.setText(
            f"Camera Error:\n{message}"
        )

    def camera_finished(self):

        self.camera_worker = None

        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)

        # Keep the error message on screen if the camera failed
        if not self.camera_failed:
            self.camera_label.clear()
            self.camera_label.setText(
                "Camera stopped"
            )

        self.set_backend_status(False)

        self.focus_status.setText("Not Started")

        self.head_pose_label.setText(
            "Waiting for camera..."
        )

        self.gaze_label.setText(
            "Waiting for camera..."
        )

    def handle_event(self, event):

        print("\nNew Communication Event:")
        print(event)
        print("-" * 50)

    def closeEvent(self, event):

        if self.camera_worker is not None:

            self.camera_worker.requestInterruption()
            self.camera_worker.wait()

        event.accept()
