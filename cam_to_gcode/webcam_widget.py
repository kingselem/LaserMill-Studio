# cam_to_gcode/webcam_widget.py
import cv2
import numpy as np
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from .tracer import trace_to_gcode


class WebcamWidget(QWidget):
    gcode_generated = pyqtSignal(list)   # emits list of gcode lines

    def __init__(self):
        super().__init__()
        self.setWindowTitle("JARVIS Cam → G-code")
        self.setGeometry(200, 200, 840, 680)

        self.cap = cv2.VideoCapture(0)
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)

        layout = QVBoxLayout(self)

        self.label = QLabel("Point camera at drawing...")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("background-color: black; color: white; font-size: 18px;")
        self.label.setMinimumSize(800, 600)
        layout.addWidget(self.label)

        btn_layout = QHBoxLayout()
        self.capture_btn = QPushButton("📸 Capture & Convert")
        self.capture_btn.clicked.connect(self.capture_and_convert)
        self.close_btn = QPushButton("Close")
        self.close_btn.clicked.connect(self.close)
        btn_layout.addWidget(self.capture_btn)
        btn_layout.addWidget(self.close_btn)
        layout.addLayout(btn_layout)

        self.timer.start(30)

    def update_frame(self):
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame = cv2.flip(frame, 1)
            h, w, ch = frame.shape
            bytes_per_line = ch * w
            img = QImage(frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            self.label.setPixmap(QPixmap.fromImage(img).scaled(
                self.label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def capture_and_convert(self):
        ret, frame = self.cap.read()
        if not ret:
            return
        frame = cv2.flip(frame, 1)
        gcode = trace_to_gcode(frame)
        self.gcode_generated.emit(gcode)
        self.close()

    def closeEvent(self, event):
        self.timer.stop()
        self.cap.release()
        super().closeEvent(event)