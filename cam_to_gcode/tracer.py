# cam_to_gcode/tracer.py – PURE PYTHON VERSION (no potrace.exe required)
import cv2
import numpy as np

def trace_to_gcode(frame, target_width_mm=100.0, laser_power=800, feed_rate=1000):
    gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
    blurred = cv2.GaussianBlur(gray, (5,5), 0)
    edges = cv2.Canny(blurred, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    gcode = [
        "; === JARVIS Cam → G-code (Pure Python) ===",
        "G21 ; millimeters",
        "G90 ; absolute positioning",
        "G0 Z5.000 ; safe height",
    ]

    if laser_power > 0:
        gcode.append(f"M3 S{laser_power}")
    else:
        gcode.append("G1 Z-1.000 F200")

    h, w = frame.shape[:2]
    scale_x = target_width_mm / w
    scale_y = target_width_mm / h

    for contour in contours:
        if len(contour) < 3:
            continue
        gcode.append("; -- new contour --")
        first = True
        for point in contour:
            x = (point[0][0] - w/2) * scale_x
            y = - (point[0][1] - h/2) * scale_y  # flip Y
            if first:
                gcode.append(f"G0 X{x:.3f} Y{y:.3f} ; rapid to start")
                if laser_power == 0:
                    gcode.append("G1 Z-1.000 F200 ; plunge")
                first = False
            gcode.append(f"G1 X{x:.3f} Y{y:.3f} F{feed_rate}")

        # close loop
        if len(contours) > 0:
            first_point = contour[0][0]
            x = (first_point[0] - w/2) * scale_x
            y = -(first_point[1] - h/2) * scale_y
            gcode.append(f"G1 X{x:.3f} Y{y:.3f}")

    gcode += [
        "G0 Z5.000 ; retract",
        "M5 ; laser off",
        "G0 X0 Y0 ; home",
        "; === END JARVIS JOB ==="
    ]
    return gcode