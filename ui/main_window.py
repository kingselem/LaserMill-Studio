# ui/main_window.py — FULL, COMPLETE, WORKING VERSION (Nov 18 2025)
from cam_to_gcode.webcam_widget import WebcamWidget
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QComboBox,
    QPushButton, QLabel, QTextEdit, QSplitter, QFrame, QFileDialog,
    QMessageBox, QGroupBox, QFormLayout, QSpinBox, QLineEdit
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

# import ollama   # ← COMMENTED OUT — safe to leave here, no crash

# Simulation mode (switch the line below for real hardware later)
from core.fake_serial_manager import FakeSerialManager as SerialManager
# from core.serial_manager import SerialManager

from visualizer.path_visualizer import PathVisualizer
from core.gcode_processor import GCodeProcessor


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()  # ← MUST be first
        self.setWindowTitle("LaserMill Studio – Educational Edition v0.5")
        self.setGeometry(100, 100, 1200, 800)

        self.serial = SerialManager()
        self.gcode_lines = []

        # === NATURAL LANGUAGE TEMPORARILY DISABLED (Ollama not ready) ===
        # self.gcode_lines = []
        # self.nl_input = QLineEdit()
        # self.nl_input.setPlaceholderText("Tell JARVIS what to make... e.g. 'Cut a 150mm circle in 6mm MDF'")
        # self.nl_input.returnPressed.connect(self.process_natural_language)

        self.init_ui()
        self.setup_connections()

        QTimer.singleShot(500, self.refresh_ports)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        # ================= LEFT PANEL =================
        left_panel = QFrame()
        left_panel.setFrameShape(QFrame.Shape.StyledPanel)
        left_panel.setMaximumWidth(350)
        left_layout = QVBoxLayout(left_panel)

        # === JARVIS NATURAL LANGUAGE INPUT (at the top) — COMMENTED OUT ===
        # nl_group = QGroupBox("JARVIS – Speak Your Part")
        # nl_layout = QVBoxLayout(nl_group)
        # self.nl_input = QLineEdit()
        # self.nl_input.setPlaceholderText("Ex: Face 200x200 to 3mm deep • Cut 100mm circle • Engrave 'UB' at 80% power")
        # self.nl_input.setStyleSheet("font-size: 14px; padding: 10px;")
        # self.nl_input.returnPressed.connect(self.process_natural_language)
        # nl_layout.addWidget(self.nl_input)
        # left_layout.addWidget(nl_group)

        # Connection group
        conn_group = QGroupBox("Machine Connection")
        conn_layout = QFormLayout(conn_group)

        self.port_combo = QComboBox()
        self.refresh_btn = QPushButton("Refresh Ports")
        self.refresh_btn.clicked.connect(self.refresh_ports)

        port_row = QHBoxLayout()
        port_row.addWidget(self.port_combo)
        port_row.addWidget(self.refresh_btn)
        conn_layout.addRow("Port:", port_row)

        self.connect_btn = QPushButton("Connect")
        self.connect_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 12px;")
        self.connect_btn.setMinimumHeight(50)
        conn_layout.addRow(self.connect_btn)

        # Emergency stop
        self.stop_btn = QPushButton("🛑 EMERGENCY STOP")
        self.stop_btn.setStyleSheet("background-color: #F44336; color: white; font-size: 20px; font-weight: bold; padding: 25px;")
        self.stop_btn.setMinimumHeight(90)
        self.stop_btn.clicked.connect(self.emergency_stop)

        # Status
        self.status_label = QLabel("State: Disconnected")
        self.status_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.mpos_label = QLabel("MPos: X0.000 Y0.000 Z0.000")
        self.wpos_label = QLabel("WPos: X0.000 Y0.000 Z0.000")

        left_layout.addWidget(conn_group)
        left_layout.addWidget(self.stop_btn)
        left_layout.addWidget(self.status_label)
        left_layout.addWidget(self.mpos_label)
        left_layout.addWidget(self.wpos_label)
        left_layout.addWidget(QLabel("<hr>"))

        # Load / Send buttons
        self.load_btn = QPushButton("Load G-code File")
        self.load_btn.clicked.connect(self.load_gcode)
        self.send_btn = QPushButton("▶ Send to Machine")
        self.send_btn.setEnabled(False)
        self.send_btn.clicked.connect(self.send_gcode)

        left_layout.addWidget(self.load_btn)
        left_layout.addWidget(self.send_btn)

        # Webcam → G-code button
        self.cam_btn = QPushButton("📷 Cam → G-code (JARVIS Mode)")
        self.cam_btn.setStyleSheet("background-color: #9C27B0; color: white; font-weight: bold; padding: 12px;")
        self.cam_btn.clicked.connect(self.open_cam_to_gcode)
        left_layout.addWidget(self.cam_btn)

        left_layout.addStretch()

        # ================= RIGHT PANEL WITH VISUALIZER =================
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        self.visualizer = PathVisualizer()
        self.visualizer.setStyleSheet("background-color: #1E1E1E; border: 1px solid #444;")

        # Converter controls
        convert_layout = QHBoxLayout()
        self.convert_btn = QPushButton("✨ Convert Z → Laser (One Click)")
        self.convert_btn.clicked.connect(self.convert_z_to_laser)
        self.power_spin = QSpinBox()
        self.power_spin.setRange(0, 1000)
        self.power_spin.setValue(800)
        self.power_spin.setSuffix(" (S-value)")
        convert_layout.addWidget(self.convert_btn)
        convert_layout.addWidget(QLabel("Power:"))
        convert_layout.addWidget(self.power_spin)
        convert_layout.addStretch()

        # Console
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setFont(QFont("Courier", 10))
        self.console.append("LaserMill Studio v0.5 — Ready (Natural language paused – Ollama not loaded)\n")

        right_layout.addWidget(QLabel("<b>2D Toolpath Visualizer</b>"))
        right_layout.addWidget(self.visualizer, 3)
        right_layout.addLayout(convert_layout)
        right_layout.addWidget(QLabel("<b>Console</b>"))
        right_layout.addWidget(self.console, 1)

        # Final assembly
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_widget)
        splitter.setSizes([350, 850])
        main_layout.addWidget(splitter)

    # ================= ALL METHODS BELOW =================
    def setup_connections(self):
        self.connect_btn.clicked.connect(self.toggle_connection)
        self.serial.connected.connect(self.on_connected)
        self.serial.rx.connect(self.log)
        self.serial.status_update.connect(self.update_status)
        self.serial.error.connect(lambda txt: self.log("ERROR: " + txt, "red"))
        self.serial.alarm.connect(lambda txt: self.log("ALARM: " + txt, "red"))

    def refresh_ports(self):
        current = self.port_combo.currentText()
        self.port_combo.clear()
        ports = SerialManager.list_ports()
        self.port_combo.addItems(ports)
        if ports:
            self.port_combo.setCurrentIndex(0)

    def toggle_connection(self):
        if not hasattr(self.serial, 'running') or not self.serial.running:
            self.connect_btn.setText("Disconnect")
            self.connect_btn.setStyleSheet("background-color: #4CAF50; color: white;")
            self.serial.connect()
        else:
            self.serial.disconnect()
            self.connect_btn.setText("Connect")
            self.connect_btn.setStyleSheet("background-color: #F44336; color: white;")

    def on_connected(self, state):
        if state:
            self.connect_btn.setText("Disconnect")
            self.connect_btn.setStyleSheet("background-color: #4CAF50; color: white;")
            self.send_btn.setEnabled(True)
            self.log("SIMULATED MACHINE CONNECTED – Ready!", "green")
        else:
            self.connect_btn.setText("Connect")
            self.connect_btn.setStyleSheet("background-color: #F44336; color: white;")
            self.send_btn.setEnabled(False)
            self.status_label.setText("State: Disconnected")

    def update_status(self, data):
        self.status_label.setText(f"State: {data['state']}")
        x, y, z = data['mpos']
        self.mpos_label.setText(f"MPos: X{x:.3f} Y{y:.3f} Z{z:.3f}")
        x, y, z = data['wpos']
        self.wpos_label.setText(f"WPos: X{x:.3f} Y{y:.3f} Z{z:.3f}")

    def emergency_stop(self):
        self.serial.send_realtime('!')
        QTimer.singleShot(100, lambda: self.serial.send_realtime('\x18'))
        self.log("!!! EMERGENCY STOP TRIGGERED !!!", "red")

    def load_gcode(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open G-code", "", "G-code (*.gcode *.nc *.txt)")
        if path:
            with open(path, "r", encoding="utf-8") as f:
                self.gcode_lines = f.readlines()
            self.visualizer.load_gcode(self.gcode_lines)
            filename = path.split('/')[-1].split('\\')[-1]
            self.log(f"Loaded & visualized: {filename} ({len(self.gcode_lines)} lines)", "green")

    def send_gcode(self):
        if not self.gcode_lines:
            QMessageBox.warning(self, "No File", "Load a G-code file first!")
            return
        self.log("=== SIMULATING JOB START ===", "green")
        for line in self.gcode_lines:
            clean = line.strip()
            if clean and not clean.startswith(('(', ';')):
                self.serial.send_command(clean)
        self.log("=== SIMULATION COMPLETE ===", "green")

    def convert_z_to_laser(self):
        if not self.gcode_lines:
            QMessageBox.warning(self, "No File", "Load a G-code file first!")
            return
        power = self.power_spin.value()
        self.gcode_lines = GCodeProcessor.z_to_laser(self.gcode_lines, laser_power=power)
        self.visualizer.load_gcode(self.gcode_lines)
        self.log("✨ Z → Laser conversion complete!", "green")
        self.log(f"   Laser power set to S{power}", "green")

    def log(self, text, color=None):
        colors = {"red": "#FF5555", "green": "#55FF55", "white": "#FFFFFF"}
        if color:
            self.console.insertHtml(f'<span style="color:{colors.get(color, "white")}"><b>{text}</b></span><br>')
        else:
            self.console.append(text)
        self.console.ensureCursorVisible()

    def open_cam_to_gcode(self):
        self.cam_widget = WebcamWidget()
        self.cam_widget.gcode_generated.connect(self.on_cam_gcode_ready)
        self.cam_widget.show()

    def on_cam_gcode_ready(self, gcode_lines):
        self.gcode_lines = gcode_lines
        self.visualizer.load_gcode(gcode_lines)
        self.log("JARVIS: Image captured → perfect G-code generated!", "green")

    # === NATURAL LANGUAGE METHODS — COMMENTED OUT UNTIL OLLAMA IS READY ===
    """
    def process_natural_language(self):
        user_text = self.nl_input.text().strip()
        if not user_text:
            return

        self.log(f"JARVIS heard: {user_text}", "green")
        self.nl_input.setEnabled(False)
        self.nl_input.setText("JARVIS thinking...")

        # Run in background so UI doesn't freeze
        self.worker = NLWorker(user_text)
        self.worker.finished.connect(self.on_gcode_from_nl)
        self.worker.start()

    def on_gcode_from_nl(self, gcode_lines):
        if "error" in gcode_lines[0].lower():
            self.log("JARVIS didn't understand. Try being more specific.", "red")
        else:
            self.gcode_lines = gcode_lines
            self.visualizer.load_gcode(gcode_lines)
            self.log("JARVIS generated perfect G-code!", "green")
        self.nl_input.setEnabled(True)
        self.nl_input.setText("")
    """

# === NLWorker CLASS — COMMENTED OUT UNTIL OLLAMA IS READY ===
"""
class NLWorker(QThread):
    finished = pyqtSignal(list)

    def __init__(self, text):
        super().__init__()
        self.text = text

    def run(self):
        prompt = f\"\"\"
You are JARVIS, Tony Stark's perfect CNC/laser assistant.
Generate clean, complete, GRBL-compatible G-code for the following request.
Use metric units (G21), absolute positioning (G90).
Include safe startup (G0 Z5, homing if needed), proper plunge, and retract at end.
For laser: use M3 Sxxx and M5.
For milling: proper depths, feeds.

User request: {self.text}

Respond ONLY with G-code lines, no explanation.
Start with a comment line summarizing the job.
\"\"\"

        try:
            response = ollama.generate(model='llama3.2:3b', prompt=prompt)
            raw = response['response'].strip()
            gcode = [f"; JARVIS: {self.text}"]
            gcode += raw.split('\n')
            self.finished.emit(gcode)
        except Exception as e:
            self.finished.emit([f"; ERROR: {str(e)}"])
"""