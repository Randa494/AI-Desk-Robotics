
import cv2

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

import connections
from application.data_store import DEFAULT_SETTINGS
from computer_vision.camera import Camera
from computer_vision.focus_detection import FocusDetector

from communication.event_manager import EventManager


class CameraWorker(QThread):

    frame_ready = Signal(QImage)
    analysis_ready = Signal(dict)
    event_ready = Signal(dict)
    error_occurred = Signal(str)

    def __init__(self, settings=None):
        super().__init__()
        self.settings = {**DEFAULT_SETTINGS, **(settings or {})}
        # A video address (robot camera) is used instead of the number
        self.camera_id = (
            connections.CAMERA_URL.strip() or self.settings["camera_id"]
        )
        self._recalibrate = False

    def request_recalibration(self):
        """Safe to call from the UI thread; applied on the next frame."""

        self._recalibrate = True

    def apply_thresholds(self, detector):
        detector.YAW_THRESHOLD = self.settings["yaw_threshold"]
        detector.PITCH_DOWN_THRESHOLD = self.settings["pitch_threshold"]
        detector.GAZE_DEVIATION_THRESHOLD = self.settings["gaze_threshold"]
        detector.DISTRACTION_TIME = self.settings["distraction_seconds"]
        detector.AWAY_TIME = self.settings["away_seconds"]

    def run(self):

        camera = Camera(self.camera_id)
        focus_detector = None

        try:

            camera.start()

            focus_detector = FocusDetector()
            self.apply_thresholds(focus_detector)
            event_manager = EventManager()

            failed = 0

            while not self.isInterruptionRequested():

                frame = camera.get_frame()

                if frame is None:
                    failed += 1
                    if failed >= 100:
                        raise RuntimeError("Camera disconnected")
                    self.msleep(30)
                    continue

                failed = 0

                if self._recalibrate:
                    self._recalibrate = False
                    focus_detector.recalibrate()

                # Computer Vision
                result = focus_detector.process(frame)

                self.analysis_ready.emit(result)

                # Generate event
                event = event_manager.process_result(result)

                if event is not None:

                    # The window forwards it to the AI backend
                    self.event_ready.emit(event)

                # Flip before drawing, so the overlay text stays readable
                if self.settings["mirror_preview"]:
                    frame = cv2.flip(frame, 1)

                # Draw analysis
                if self.settings["show_overlay"]:
                    frame = focus_detector.draw(frame, result)

                # Convert frame to QImage
                rgb_frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                height, width, channels = rgb_frame.shape

                image = QImage(
                    rgb_frame.data,
                    width,
                    height,
                    channels * width,
                    QImage.Format.Format_RGB888
                ).copy()

                self.frame_ready.emit(image)

                self.msleep(30)

        except Exception as error:

            self.error_occurred.emit(str(error))

        finally:

            try:
                if focus_detector is not None:
                    focus_detector.close()

            except Exception as error:
                self.error_occurred.emit(
                    f"Focus Detector cleanup error: {error}"
                )

            try:
                camera.release()

            except Exception as error:
                self.error_occurred.emit(
                    f"Camera cleanup error: {error}"
                )
