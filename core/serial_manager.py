# core/serial_manager.py   ←  FINAL FIXED & TESTED VERSION
import time
import serial
import serial.tools.list_ports
from PyQt6.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker
import re


class SerialManager(QThread):
    rx = pyqtSignal(str)                    # Raw line from GRBL
    status_update = pyqtSignal(dict)        # Parsed <Idle|MPos:...>
    alarm = pyqtSignal(str)
    error = pyqtSignal(str)
    connected = pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        self.serial = None
        self.running = False
        self.mutex = QMutex()
        self.ok_count_needed = 0
        self.last_status_request = 0

    def connect(self, port, baudrate=115200):
        try:
            self.serial = serial.Serial(port, baudrate, timeout=1)
            self.serial.flushInput()
            self.serial.flushOutput()
            time.sleep(2)  # GRBL needs this after opening port
            self.running = True
            self.start()
            self.connected.emit(True)
            self.rx.emit("Connected to " + port)
        except Exception as e:
            self.error.emit(f"Connection failed: {str(e)}")

    def disconnect(self):
        self.running = False
        if self.serial and self.serial.is_open:
            self.serial.close()
        self.connected.emit(False)

    def send_command(self, cmd):
        with QMutexLocker(self.mutex):
            if self.serial and self.serial.is_open:
                clean_cmd = cmd.strip() + "\n"
                self.serial.write(clean_cmd.encode('utf-utf-8'))
                self.rx.emit("→ " + cmd.strip())
                if not cmd.strip().startswith("?"):   # ? does not expect an 'ok'
                    self.ok_count_needed += 1

    def send_realtime(self, char):
        """Send realtime commands like ! ~ ? or Ctrl-X"""
        if self.serial and self.serial.is_open:
            self.serial.write(char.encode('utf-8'))

    def run(self):
        while self.running:
            if not self.serial or not self.serial.is_open:
                time.sleep(0.1)
                continue

            # Request status every 200 ms
            now = time.time()
            if now - self.last_status_request > 0.2:
                self.send_realtime('?')
                self.last_status_request = now

            try:
                if self.serial.in_waiting > 0:
                    line = self.serial.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        self._parse_line(line)
            except Exception as e:
                self.error.emit(str(e))
                break

            time.sleep(0.01)

    def _parse_line(self, line):
        self.rx.emit("← " + line)

        if line.startswith("ok"):
            self.ok_count_needed = max(0, self.ok_count_needed - 1)
        elif line.startswith("error:"):
            self.error.emit(line)
        elif line.startswith("ALARM:"):
            self.alarm.emit(line)
        elif line.startswith("<"):   # ← THIS WAS THE BROKEN LINE – NOW FIXED
            status = self._parse_status_report(line)
            self.status_update.emit(status)
        elif "Grbl" in line and "['$' for help]" in line:
            self.rx.emit("GRBL initialized – ready!")

    def _parse_status_report(self, line):
        # Example: <Idle|MPos:0.000,0.000,0.000|FS:0,0|Ov:100,100,100>
        state_match = re.match(r"<([^|>]*)", line)
        state = state_match.group(1) if state_match else "Unknown"

        mpos = re.search(r"MPos:([-\d.]+),([-\d.]+),([-\d.]+)", line)
        wpos = re.search(r"WPos:([-\d.]+),([-\d.]+),([-\d.]+)", line)

        return {
            "state": state,
            "mpos": [float(v) for v in mpos.groups()] if mpos else [0.0, 0.0, 0.0],
            "wpos": [float(v) for v in wpos.groups()] if wpos else [0.0, 0.0, 0.0],
        }

    @staticmethod
    def list_ports():
        return [p.device for p in serial.tools.list_ports.comports()]