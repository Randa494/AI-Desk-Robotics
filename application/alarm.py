"""Reminder sound and the pop-up window shown on top of other programs."""

import math
import struct
import sys
import tempfile
import wave
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication, QDialog, QHBoxLayout, QVBoxLayout
)

from application.widgets import button, plain_label


RATE = 22050
# The reminder sound stops by itself after this long
ALARM_LIMIT_MS = 60_000


def write_chime(path):
    """A short ringtone-style melody, played twice, so it can be looped."""

    # 0 is a rest
    phrase = (784, 988, 1175, 988, 1568, 0, 1175, 1568)
    notes = phrase + phrase
    step = int(RATE * 0.14)
    ring = int(RATE * 0.45)         # each note fades out over the next ones
    total = step * len(notes) + int(RATE * 0.6)
    mix = [0.0] * total

    for index, frequency in enumerate(notes):
        start = index * step

        for i in range(min(ring, total - start)):
            if not frequency:
                break

            moment = i / RATE
            fade = min(1.0, i / 60) * math.exp(-moment * 9)
            angle = 2 * math.pi * frequency * moment
            # The overtone gives a wooden, marimba-like tone
            value = math.sin(angle) + 0.3 * math.sin(4 * angle)
            mix[start + i] += value * fade

    loudest = max(abs(value) for value in mix)
    samples = [int(value / loudest * 28000) for value in mix]

    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(struct.pack(f"<{len(samples)}h", *samples))


class Sound:

    def __init__(self):
        self.path = Path(tempfile.gettempdir()) / "ai_desk_robot_chime.wav"
        # Rewritten once per run, so a changed melody is picked up
        self.written = False
        self.timer = QTimer()
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.stop)
        self.looping = False

    def play(self, repeat=False):
        """Play once, or keep repeating until stop() is called."""

        # A single chime must not cut off a ringing reminder
        if self.looping and not repeat:
            return

        if sys.platform != "win32":
            QApplication.beep()
            return

        import winsound

        try:
            if not self.written:
                write_chime(self.path)
                self.written = True

            flags = winsound.SND_FILENAME | winsound.SND_ASYNC

            if repeat:
                flags |= winsound.SND_LOOP
                self.looping = True
                self.timer.start(ALARM_LIMIT_MS)

            winsound.PlaySound(str(self.path), flags)

        except (OSError, RuntimeError) as error:
            print("Could not play the sound:", error)
            QApplication.beep()

    def stop(self):
        self.timer.stop()

        if self.looping and sys.platform == "win32":
            import winsound
            winsound.PlaySound(None, 0)

        self.looping = False


class ReminderPopup(QDialog):
    """Stays above other windows until the user answers."""

    snoozed = Signal(int)
    done = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Reminder")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(16)

        layout.addWidget(plain_label("Reminder", "hint"))
        self.message = plain_label("", "status_value")
        layout.addWidget(self.message)

        buttons = QHBoxLayout()

        for minutes in (5, 10):
            snooze = button(f"Snooze {minutes} min")
            snooze.setAutoDefault(False)
            snooze.clicked.connect(
                lambda checked=False, m=minutes: self.snoozed.emit(m)
            )
            buttons.addWidget(snooze)

        buttons.addStretch()
        finish = button("OK", "primary")
        finish.clicked.connect(self.done.emit)
        buttons.addWidget(finish)
        layout.addLayout(buttons)

    def reject(self):
        # Closing the window or pressing Esc counts as OK
        self.done.emit()
