# visualizer/path_visualizer.py   ←  CRASH-PROOF FINAL VERSION
import re
from PyQt6.QtGui import QPainter, QPen, QColor, QFont   # ← ADD QFont HERE
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QPen, QColor
from PyQt6.QtCore import Qt, QPointF


class PathVisualizer(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(600, 600)
        self.paths = []          # list of (pen, [QPointF, ...])
        self.bounds = None
        self.scale = 1.0
        self.offset = (0, 0)
        self.current_pos = [0.0, 0.0]

    def load_gcode(self, gcode_lines):
        self.paths = []
        self.current_pos = [0.0, 0.0]
        rapid_pen = QPen(QColor("#4488FF"), 1.5, Qt.PenStyle.DashLine)
        feed_pen = QPen(QColor("#00FF00"), 2.5, Qt.PenStyle.SolidLine)
        laser_pen = QPen(QColor("#FF0000"), 3.5, Qt.PenStyle.SolidLine)

        current_pen = rapid_pen
        points = []

        for raw_line in gcode_lines:
            line = raw_line.strip().upper()

            # Skip empty lines and full-line comments
            if not line or line.startswith(('(', ';', '%')):
                continue

            # Start new segment on mode change
            if 'G0' in line or 'G00' in line:
                if points:
                    self.paths.append((current_pen, points[:]))
                current_pen = rapid_pen
                points = [QPointF(self.current_pos[0], self.current_pos[1])]
            elif 'G1' in line or 'G01' in line or 'G2' in line or 'G3' in line:
                if 'M3' in line or 'M4' in line or 'S' in line and any(c.isdigit() for c in line.split('S')[-1]):
                    current_pen = laser_pen
                else:
                    current_pen = feed_pen
                if points and current_pen != (self.paths[-1][0] if self.paths else None):
                    if points:
                        self.paths.append((self.paths[-1][0] if self.paths else current_pen, points[:]))
                    points = [points[-1]] if points else [QPointF(self.current_pos[0], self.current_pos[1])]

            # Extract X and Y safely
            try:
                x_match = re.search(r'X([-\d.]+)', line)
                y_match = re.search(r'Y([-\d.]+)', line)
                if x_match:
                    self.current_pos[0] = float(x_match.group(1))
                if y_match:
                    self.current_pos[1] = float(y_match.group(1))
                points.append(QPointF(self.current_pos[0], self.current_pos[1]))
            except:
                continue  # ignore malformed lines silently

        # Add final segment
        if points:
            self.paths.append((current_pen, points))

        self.calculate_bounds()
        self.update()

    def calculate_bounds(self):
        if not self.paths:
            self.bounds = None
            return

        min_x = min_y = float('inf')
        max_x = max_y = float('-inf')

        for _, point_list in self.paths:
            for p in point_list:
                min_x = min(min_x, p.x())
                max_x = max(max_x, p.x())
                min_y = min(min_y, p.y())
                max_y = max(max_y, p.y())

        margin = 10
        w = max_x - min_x + 2 * margin
        h = max_y - min_y + 2 * margin

        if w <= 0 or h <= 0:
            self.bounds = None
            return

        self.scale = min(self.width() / w, self.height() / h) * 0.9
        self.offset = (
            (self.width() - w * self.scale) / 2 - min_x * self.scale,
            (self.height() - h * self.scale) / 2 - min_y * self.scale
        )
        self.bounds = (min_x, min_y, max_x, max_y)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#0F0F0F"))

        if not self.bounds:
            painter.setPen(QColor("#AAAAAA"))
            painter.setFont(QFont("Arial", 16))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Load G-code to see toolpath\nBlue = Rapid • Green = Cut • Red = Laser")
            return

        for pen, points in self.paths:
            painter.setPen(pen)
            scaled = []
            for p in points:
                sx = p.x() * self.scale + self.offset[0]
                sy = self.height() - (p.y() * self.scale + self.offset[1])  # Y flip for normal coordinates
                scaled.append(QPointF(sx, sy))
            if len(scaled) > 1:
                painter.drawPolyline(scaled)

        # Draw origin cross
        painter.setPen(QPen(QColor("white"), 1))
        o_x = 0 * self.scale + self.offset[0]
        o_y = self.height() - (0 * self.scale + self.offset[1])
        painter.drawLine(int(o_x - 15), int(o_y), int(o_x + 15), int(o_y))
        painter.drawLine(int(o_x), int(o_y - 15), int(o_x), int(o_y + 15))