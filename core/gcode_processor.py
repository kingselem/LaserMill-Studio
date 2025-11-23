# core/gcode_processor.py
import re

class GCodeProcessor:
    @staticmethod
    def z_to_laser(gcode_lines, laser_power=800, constant_power=True):
        """
        Converts milling G-code (Z up/down) → laser G-code (M3/M5 + optional S-power)
        laser_power: 0-1000 (GRBL standard)
        constant_power: True → M3 Sxxx (on) / M5 (off)
                        False → M4 Sxxx (dynamic power, future use)
        """
        modified = []
        laser_on = False

        for raw_line in gcode_lines:
            line = raw_line.strip()
            if not line or line.startswith(('(', '%', ';')):
                modified.append(raw_line)
                continue

            z_match = re.search(r'Z([-\d.]+)', line, re.IGNORECASE)
            if z_match:
                z_val = float(z_match.group(1))

                if z_val < 0:  # Cutting / laser ON
                    if not laser_on:
                        mode = "M3" if constant_power else "M4"
                        modified.append(f"{mode} S{laser_power} ; Laser ON\n")
                        laser_on = True

                    # Remove Z from line
                    new_line = re.sub(r'\s*Z[-\d.]+', '', line, flags=re.IGNORECASE).strip()
                    if new_line:
                        modified.append(new_line + "\n")

                else:  # Z up / laser OFF
                    if laser_on:
                        modified.append("M5 ; Laser OFF\n")
                        laser_on = False

                    new_line = re.sub(r'\s*Z[-\d.]+', '', line, flags=re.IGNORECASE).strip()
                    if new_line:
                        modified.append(new_line + "\n")
            else:
                modified.append(raw_line)

        # Ensure laser is off at end
        if laser_on:
            modified.append("M5 ; Safety: Laser OFF at end\n")

        return modified