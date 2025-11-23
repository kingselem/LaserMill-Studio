# main.py   ←  ONLY THIS
import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("LaserMill Studio")
    app.setApplicationVersion("0.5")
    app.setOrganizationName("EA Robotics")

    window = MainWindow()
    window.show()
    sys.exit(app.exec())
