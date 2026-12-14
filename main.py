
import sys

from PySide6.QtWidgets import QApplication
from application.main_window import MainWindow


app = QApplication(sys.argv)

window = MainWindow()
window.show()
window.connect_backend()

sys.exit(app.exec())
