# core/fake_serial_manager.py
import time
import random
from PyQt6.QtCore import QThread, pyqtSignal, QTimer

class FakeSerialManager(QThread):
    rx = pyqtSignal(str)
    status_update = pyqtSignal(dict)
    alarm = pyqtSignal(str)
    error = pyqtSignal(str)
    connected = pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        self.running = False
        self.current_state = "Idle"
        self.mpos = [0.0, 0.0, 10.0]   # Start safe above material
        self.wpos = [0.0, 0.0, 10.0]
        self.feed_rate = 0
        self.spindle_speed = 0
        self.job_running = False

    def connect(self, port=None):
        self.running = True
        self.start()
        self.connected.emit(True)
        self.rx.emit("Connected to SIMULATED MACHINE (3018-Pro Style)")
        time.sleep(0.5)
        self.rx.emit("Grbl 1.1f ['$' for help]")

    def disconnect(self):
        self.running = False
        self.connected.emit(False)

    def send_command(self, cmd):
        cmd = cmd.strip().upper()
        self.rx.emit("→ " + cmd)

        if "G0" in cmd or "G1" in cmd or "G2" in cmd or "G3" in cmd:
            # Simulate movement
            import re
            x = re.search(r'X([-\d.]+)', cmd)
            y = re.search(r'Y([-\d.]+)', cmd)
            z = re.search(r'Z([-\d.]+)', cmd)
            if x: self.mpos[0] = float(x.group(1))
            if y: self.mpos[1] = float(y.group(1))
            if z: self.mpos[2] = float(z.group(1))
            self.wpos = self.mpos[:]  # No WCO in sim

            if self.job_running:
                self.current_state = "Run"
            QTimer.singleShot(random.randint(50, 300), lambda: self.rx.emit("ok"))

        elif cmd == "M3" or "S" in cmd:
            self.current_state = "Run"
            self.job_running = True
            QTimer.singleShot(100, lambda: self.rx.emit("ok"))
        elif cmd == "M5":
            self.current_state = "Idle"
            self.job_running = False
            QTimer.singleShot(100, lambda: self.rx.emit("ok"))
        else:
            QTimer.singleShot(100, lambda: self.rx.emit("ok"))

    def send_realtime(self, char):
        if char == '!':
            self.current_state = "Hold"
            self.rx.emit("<!> Feed Hold")
        elif char == '~':
            self.current_state = "Run"
            self.rx.emit("<~> Resume")
        elif char == '\x18':  # Ctrl-X
            self.current_state = "Alarm"
            self.rx.emit("<Ctrl-X> Soft Reset")
            QTimer.singleShot(500, self.reset_after_alarm)

    def reset_after_alarm(self):
        self.current_state = "Idle"
        self.mpos = [0, 0, 10]
        self.wpos = [0, 0, 10]
        self.rx.emit("Grbl reset complete")

    def run(self):
        while self.running:
            # Simulate real-time status reports
            state_report = f"<{self.current_state}|MPos:{self.mpos[0]:.3f},{self.mpos[1]:.3f},{self.mpos[2]:.3f}|FS:{self.feed_rate},{self.spindle_speed}>"
            self.status_update.emit({
                "state": self.current_state,
                "mpos": self.mpos[:],
                "wpos": self.wpos[:]
            })
            time.sleep(0.2)

    @staticmethod
    def list_ports():
        return ["SIMULATED MACHINE (No Hardware Needed)"]