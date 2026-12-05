# -*- coding: utf-8 -*-
"""
Script Name: althdg.py
Description: Display alt, heading with coordinates and speed
Author: Matt Eckelman
Created: 2026-12-01
Version: 2.3
Usage: python3 on Raspberry Pi Pico
"""


from machine import Pin, SPI, PWM, UART
import framebuf
import time

BL = 13
DC = 8
RST = 12
MOSI = 11
SCK = 10
CS = 9
METERS_TO_FEET = 3.28084
USE_ELLIPSOID_HEIGHT = False   # True -> adds GGA geoid separation (parts[11])
ELEV_OFFSET_FT = 0.0         # Optional manual offset in feet (e.g., 80 or -80)
ELEV_WINDOW_SIZE = 5         # Number of recent fixes to average
MIN_MOVING_MPH = 2.0         # Clamp stationary GNSS speed jitter below 2.0 mph




class LCD_1inch8(framebuf.FrameBuffer):
    def __init__(self):
        self.width = 161
        self.height = 130

        self.cs = Pin(CS, Pin.OUT)
        self.rst = Pin(RST, Pin.OUT)

        self.cs(1)
        self.spi = SPI(1, 10_000_000, polarity=0, phase=0, sck=Pin(SCK), mosi=Pin(MOSI), miso=None)
        self.dc = Pin(DC, Pin.OUT)
        self.dc(1)
        self.buffer = bytearray(self.height * self.width * 2)
        super().__init__(self.buffer, self.width, self.height, framebuf.RGB565)
        self.init_display()

        # BGR color values used by this panel
        self.WHITE = 0xFFFF
        self.BLACK = 0x0000
        self.GREEN = 0x001F
        self.BLUE = 0xF800
        self.RED = 0x07E0

    def write_cmd(self, cmd):
        self.cs(1)
        self.dc(0)
        self.cs(0)
        self.spi.write(bytearray([cmd]))
        self.cs(1)

    def write_data(self, buf):
        self.cs(1)
        self.dc(1)
        self.cs(0)
        self.spi.write(bytearray([buf]))
        self.cs(1)

    def init_display(self):
        """Initialize display"""
        self.rst(1)
        self.rst(0)
        self.rst(1)

        self.write_cmd(0x36)
        self.write_data(0x70)

        self.write_cmd(0x3A)
        self.write_data(0x05)

        # ST7735R Frame Rate
        self.write_cmd(0xB1)
        self.write_data(0x01)
        self.write_data(0x2C)
        self.write_data(0x2D)

        self.write_cmd(0xB2)
        self.write_data(0x01)
        self.write_data(0x2C)
        self.write_data(0x2D)

        self.write_cmd(0xB3)
        self.write_data(0x01)
        self.write_data(0x2C)
        self.write_data(0x2D)
        self.write_data(0x01)
        self.write_data(0x2C)
        self.write_data(0x2D)

        self.write_cmd(0xB4)  # Column inversion
        self.write_data(0x07)

        # ST7735R Power Sequence
        self.write_cmd(0xC0)
        self.write_data(0xA2)
        self.write_data(0x02)
        self.write_data(0x84)
        self.write_cmd(0xC1)
        self.write_data(0xC5)

        self.write_cmd(0xC2)
        self.write_data(0x0A)
        self.write_data(0x00)

        self.write_cmd(0xC3)
        self.write_data(0x8A)
        self.write_data(0x2A)
        self.write_cmd(0xC4)
        self.write_data(0x8A)
        self.write_data(0xEE)

        self.write_cmd(0xC5)  # VCOM
        self.write_data(0x0E)

        # ST7735R Gamma Sequence
        self.write_cmd(0xE0)
        self.write_data(0x0F)
        self.write_data(0x1A)
        self.write_data(0x0F)
        self.write_data(0x18)
        self.write_data(0x2F)
        self.write_data(0x28)
        self.write_data(0x20)
        self.write_data(0x22)
        self.write_data(0x1F)
        self.write_data(0x1B)
        self.write_data(0x23)
        self.write_data(0x37)
        self.write_data(0x00)
        self.write_data(0x07)
        self.write_data(0x02)
        self.write_data(0x10)

        self.write_cmd(0xE1)
        self.write_data(0x0F)
        self.write_data(0x1B)
        self.write_data(0x0F)
        self.write_data(0x17)
        self.write_data(0x33)
        self.write_data(0x2C)
        self.write_data(0x29)
        self.write_data(0x2E)
        self.write_data(0x30)
        self.write_data(0x30)
        self.write_data(0x39)
        self.write_data(0x3F)
        self.write_data(0x00)
        self.write_data(0x07)
        self.write_data(0x03)
        self.write_data(0x10)

        self.write_cmd(0xF0)  # Enable test command
        self.write_data(0x01)

        self.write_cmd(0xF6)  # Disable ram power save mode
        self.write_data(0x00)

        # Sleep out
        self.write_cmd(0x11)
        time.sleep_ms(120)

        # Turn on the LCD display
        self.write_cmd(0x29)

    def show(self):
        self.write_cmd(0x2A)
        self.write_data(0x00)
        self.write_data(0x01)
        self.write_data(0x00)
        self.write_data(0xF1)

        self.write_cmd(0x2B)
        self.write_data(0x00)
        self.write_data(0x01)
        self.write_data(0x00)
        self.write_data(0xF1)

        self.write_cmd(0x2C)

        self.cs(1)
        self.dc(1)
        self.cs(0)
        self.spi.write(self.buffer)
        self.cs(1)

    def text_scaled(self, text, x, y, color, scale=2):
        """Draw built-in 8x8 font scaled by an integer factor (e.g. scale=2 -> 16x16)."""
        char_buf = bytearray(8 * 8 * 2)
        char_fb = framebuf.FrameBuffer(char_buf, 8, 8, framebuf.RGB565)
        fg = color

        for idx, ch in enumerate(text):
            cx = x + idx * 8 * scale
            if cx >= self.width:
                break
            char_fb.fill(0)
            char_fb.text(ch, 0, 0, 0xFFFF)

            for py in range(8):
                sy = y + py * scale
                if sy >= self.height:
                    break
                for px in range(8):
                    if char_fb.pixel(px, py):
                        sx = cx + px * scale
                        if sx < self.width:
                            self.fill_rect(sx, sy, scale, scale, fg)


def checksum_ok(sentence):
    if "*" not in sentence:
        return False
    body, csum = sentence[1:].split("*", 1)
    calc = 0
    for ch in body:
        calc ^= ord(ch)
    try:
        return calc == int(csum[:2], 16)
    except ValueError:
        return False


def _nmea_to_ddmmm(val_str, hemi):
    if not val_str or not hemi:
        return None
    try:
        raw = float(val_str)
    except ValueError:
        return None
    deg = int(raw // 100)
    mins = raw - (deg * 100)
    return "{:02d} {:06.3f}{}".format(deg, mins, hemi)

def show_boot_screen(lcd, cyan):
    lcd.fill(lcd.BLACK)
    lcd.text_scaled("ALTHDG", 4, 16, cyan, scale=2)
    lcd.text("v2.3 GPS NAV", 4, 48, lcd.WHITE)
    lcd.text("MattE Labs", 4, 72, lcd.GREEN)
    lcd.show()
    time.sleep_ms(3000)

def poll_gps_data(uart, gps):
    while uart.any():
        raw_line = uart.readline()
        if not raw_line:
            break

        try:
            line = raw_line.decode("ascii", "ignore").strip()
        except Exception:
            continue

        if not line.startswith("$") or not checksum_ok(line):
            continue

        body = line[1:].split("*", 1)[0]
        parts = body.split(",")
        msg = parts[0]

        if msg in ("GPGGA", "GNGGA") and len(parts) > 9:
            if parts[6] in ("1", "2", "4", "5"):
                gps["has_fix"] = True
                lat = _nmea_to_ddmmm(parts[2], parts[3])
                lon = _nmea_to_ddmmm(parts[4], parts[5])
                if lat:
                    gps["lat"] = lat
                if lon:
                    gps["lon"] = lon
                if parts[9]:
                    try:
                        alt_m = float(parts[9])
                        if USE_ELLIPSOID_HEIGHT and len(parts) > 11 and parts[11]:
                            alt_m += float(parts[11])

                        elev_ft = (alt_m * METERS_TO_FEET) + ELEV_OFFSET_FT
                        samples = gps.setdefault("elev_samples", [])
                        samples.append(elev_ft)
                        if len(samples) > ELEV_WINDOW_SIZE:
                            samples.pop(0)

                        gps["elev_ft"] = int(round(sum(samples) / len(samples)))
                    except ValueError:
                        pass

        elif msg in ("GPRMC", "GNRMC") and len(parts) > 8:
            if parts[2] == "A":
                gps["has_fix"] = True
                lat = _nmea_to_ddmmm(parts[3], parts[4])
                lon = _nmea_to_ddmmm(parts[5], parts[6])
                if lat:
                    gps["lat"] = lat
                if lon:
                    gps["lon"] = lon
                if parts[7]:
                    try:
                        spd = float(parts[7]) * 1.15078
                        gps["spd_mph"] = 0.0 if spd < MIN_MOVING_MPH else spd
                    except ValueError:
                        pass
                if parts[8] and gps["spd_mph"] >= MIN_MOVING_MPH:
                    try:
                        gps["hdg_deg"] = int(round(float(parts[8]))) % 360
                    except ValueError:
                        pass
    return gps

def main():
    pwm = PWM(Pin(BL))
    pwm.freq(1000)
    pwm.duty_u16(32768)

    lcd = LCD_1inch8()
    lcd.fill(lcd.BLACK)
    lcd.show()

    uart = UART(1, baudrate=115200, tx=Pin(4), rx=Pin(5), timeout=50)
    
    gps = {
        "has_fix": False,
        "elev_ft": None,
        "hdg_deg": 0,
        "spd_mph": 0.0,
        "lat": "-- --.---",
        "lon": "--- --.---",
    }
    cyan = 0x07FF
    show_boot_screen(lcd, cyan)
    while True:
        poll_gps_data(uart, gps)

        if gps["has_fix"] and gps["elev_ft"] is not None:
            elev_str = "{:d}ft".format(gps["elev_ft"])
            hdg_str = "Hdg:{:03d}".format(gps["hdg_deg"])
            spd_str = "{:.1f}mph".format(gps["spd_mph"])
            lat_str = "Lat {}".format(gps["lat"])
            lon_str = "Lon {}".format(gps["lon"])
        else:
            elev_str = "-----ft"
            hdg_str = "No Fix"
            spd_str = "---mph"
            lat_str = "Lat -- --.---"
            lon_str = "Lon --- --.---"

        lcd.fill(lcd.BLACK)
        lcd.text_scaled(elev_str, 4, 35, lcd.WHITE, scale=2)
        lcd.text_scaled(hdg_str, 4, 6, cyan, scale=2)
        lcd.text_scaled(spd_str, 4, 62, lcd.WHITE, scale=1)
        lcd.text(lat_str, 4, 85, lcd.WHITE)
        lcd.text(lon_str, 4, 100, lcd.WHITE)
        lcd.show()

        time.sleep_ms(500)


if __name__ == "__main__":
    main()
