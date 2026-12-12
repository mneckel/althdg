# -*- coding: utf-8 -*-
"""
Script Name: gps_clock.py
Rev: 3.5.1
Description: Natural GPS clock on a 128x64 SH1106 OLED driven by a
             REYAX RYS352A GNSS module on UART0 (GP0/GP1), dynamically
             setting the time zone from GPS coordinates via tz_zones.py.
Author: Matt Eckelman
Created: 2026-12-02
Updated: 2026-12-12
Usage: MicroPython on Raspberry Pi Pico / Pico 2
"""

import framebuf
import time
from machine import I2C, Pin, UART
from sh1106 import SH1106_I2C
from tz_zones import lookup_timezone

# --- Hardware Setup ---
WIDTH = 128
HEIGHT = 64

# OLED: I2C0 on GP4 (SDA) / GP5 (SCL)
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000)
devices = i2c.scan()
oled_addr = 0x3C if 0x3C in devices else 0x3D
oled = SH1106_I2C(WIDTH, HEIGHT, i2c, addr=oled_addr)

# REYAX RYS352A GNSS on UART0: GP0 (TX) / GP1 (RX), 115200 8N1
uart = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1), timeout=200)

# Fallback offset if no GPS fix yet or coordinate is outside CONUS/AK/HI
FALLBACK_TZ_OFFSET_HOURS = -7
DST_ACTIVE = False
SHOW_AM_PM = False  # Set True for 12-hour clock with AM/PM


def draw_scaled_text(text: str, x: int, y: int, scale: int = 1):
    """Render standard 8x8 bitmap font scaled by an integer factor onto `oled`."""
    if not text or scale < 1:
        return
    src_w = len(text) * 8
    src_h = 8
    buf = bytearray(((src_w + 7) // 8) * src_h)
    fb = framebuf.FrameBuffer(buf, src_w, src_h, framebuf.MONO_HLSB)
    fb.fill(0)
    fb.text(text, 0, 0, 1)

    for sy in range(src_h):
        for sx in range(src_w):
            if fb.pixel(sx, sy):
                oled.fill_rect(x + sx * scale, y + sy * scale, scale, scale, 1)


def verify_nmea_checksum(sentence: str) -> bool:
    sentence = sentence.strip()
    if not sentence.startswith("$") or "*" not in sentence:
        return False
    body, csum_hex = sentence[1:].split("*", 1)
    calc = 0
    for ch in body:
        calc ^= ord(ch)
    try:
        return calc == int(csum_hex[:2], 16)
    except ValueError:
        return False


def parse_nmea_time(hhmmss: str):
    if not hhmmss or len(hhmmss) < 6:
        return None
    try:
        return (int(hhmmss[0:2]), int(hhmmss[2:4]), int(float(hhmmss[4:])))
    except ValueError:
        return None


def parse_nmea_lat(val: str, hemi: str):
    """Convert NMEA ddmm.mmmm + N/S to signed decimal degrees."""
    if not val or hemi not in ("N", "S"):
        return None
    try:
        deg_len = 2
        deg = int(val[:deg_len])
        minutes = float(val[deg_len:])
        dec = deg + (minutes / 60.0)
        return -dec if hemi == "S" else dec
    except ValueError:
        return None


def parse_nmea_lon(val: str, hemi: str):
    """Convert NMEA dddmm.mmmm + E/W to signed decimal degrees."""
    if not val or hemi not in ("E", "W"):
        return None
    try:
        deg_len = 3
        deg = int(val[:deg_len])
        minutes = float(val[deg_len:])
        dec = deg + (minutes / 60.0)
        return -dec if hemi == "W" else dec
    except ValueError:
        return None


def update_timezone_from_coords(gps_state: dict):
    lat = gps_state["lat"]
    lon = gps_state["lon"]
    tz_info = lookup_timezone(lat, lon, dst_active=DST_ACTIVE)
    gps_state["tz_info"] = tz_info
    if tz_info is not None:
        gps_state["tz_offset_hours"] = tz_info["offset_hours"]
    else:
        gps_state["tz_offset_hours"] = FALLBACK_TZ_OFFSET_HOURS


def poll_gps(gps_state: dict):
    """Drain available RYS352A NMEA sentences and update time, position, and satellites."""
    coords_updated = False

    while uart.any():
        raw = uart.readline()
        if not raw:
            break
        try:
            line = raw.decode("ascii", "ignore").strip()
        except Exception:
            continue

        if not verify_nmea_checksum(line):
            continue

        parts = line.split("*")
        fields = parts[0].split(",")
        msg = fields[0]  # e.g., $GPGGA, $GNGGA, $GPRMC, $GNRMC, $GPGSV

        if msg.endswith("GGA") and len(fields) >= 10:
            utc_t = parse_nmea_time(fields[1])
            lat = parse_nmea_lat(fields[2], fields[3])
            lon = parse_nmea_lon(fields[4], fields[5])
            fix_q = int(fields[6]) if fields[6].isdigit() else 0
            sats_u = int(fields[7]) if fields[7].isdigit() else None
            try:
                alt_m = float(fields[9]) if fields[9] else None
            except ValueError:
                alt_m = None

            if utc_t:
                gps_state["utc_time"] = utc_t
            gps_state["fix_quality"] = fix_q
            if sats_u is not None:
                gps_state["sats_used"] = sats_u
            if fix_q > 0 and alt_m is not None:
                gps_state["elevation_m"] = alt_m
            if fix_q > 0 and lat is not None and lon is not None:
                gps_state["lat"] = lat
                gps_state["lon"] = lon
                coords_updated = True

        elif msg.endswith("GSV") and len(fields) >= 4:
            constellation = msg[1:3]
            if fields[3].isdigit():
                seen = int(fields[3])
                gps_state["gsv_by_constellation"][constellation] = seen
                gps_state["sats_in_view"] = sum(gps_state["gsv_by_constellation"].values())

        elif msg.endswith("RMC") and len(fields) >= 7:
            utc_t = parse_nmea_time(fields[1])
            if utc_t:
                gps_state["utc_time"] = utc_t
            valid = (fields[2] == "A")
            gps_state["rmc_valid"] = valid
            lat = parse_nmea_lat(fields[3], fields[4])
            lon = parse_nmea_lon(fields[5], fields[6])
            if valid and lat is not None and lon is not None:
                gps_state["lat"] = lat
                gps_state["lon"] = lon
                coords_updated = True

    if coords_updated:
        update_timezone_from_coords(gps_state)


def apply_tz_offset(utc_time_tuple, offset_hours: int):
    """Return (hh, mm, ss) shifted by offset_hours, wrapped to 0..23h."""
    if not utc_time_tuple:
        return None
    hh, mm, ss = utc_time_tuple
    total_seconds = (hh * 3600 + mm * 60 + int(ss)) + (offset_hours * 3600)
    day_seconds = 86400
    wrapped = total_seconds % day_seconds
    return (wrapped // 3600, (wrapped % 3600) // 60, wrapped % 60)


def format_clock_str(hh: int, mm: int, ss: int, use_12h: bool = False):
    """Return (main_time_str, suffix_str) for clean clock rendering."""
    if not use_12h:
        return "{:02d}:{:02d}:{:02d}".format(hh, mm, ss), ""
    suffix = "AM" if hh < 12 else "PM"
    h12 = hh % 12
    if h12 == 0:
        h12 = 12
    return "{:02d}:{:02d}:{:02d}".format(h12, mm, ss), suffix


def fix_badge(gps_state: dict) -> str:
    fq = gps_state["fix_quality"]
    if fq >= 2:
        return "DGPS"
    if fq == 1:
        return "LOCK"
    if gps_state["rmc_valid"]:
        return "TIME"
    return "NOFIX"


def zone_label(gps_state: dict) -> str:
    tz_info = gps_state["tz_info"]
    offset = gps_state["tz_offset_hours"]
    if tz_info:
        return "{} {:+d}".format(tz_info["tz_name"], offset)
    if gps_state["lat"] is not None and gps_state["lon"] is not None:
        return "OUT {:+d}".format(offset)
    return "DEF {:+d}".format(offset)


def render_clock(gps_state: dict):
    oled.fill(0)

    # Top bar: active zone/offset on left, fix badge on right
    z_str = zone_label(gps_state)
    status = fix_badge(gps_state)
    oled.text(z_str[:15], 0, 0)
    oled.text(status, WIDTH - len(status) * 8, 0)
    oled.hline(0, 10, WIDTH, 1)

    utc_t = gps_state["utc_time"]
    if utc_t:
        offset = gps_state["tz_offset_hours"]
        loc_t = apply_tz_offset(utc_t, offset)
        lhh, lmm, lss = loc_t
        clock_str, suffix = format_clock_str(lhh, lmm, lss, use_12h=SHOW_AM_PM)

        # "LOC " (32 px) + "HH:MM:SS" (64 px) = 96 px wide at scale=1
        draw_scaled_text("LOC ", 0, 18, scale=1)
        draw_scaled_text(clock_str, 32, 18, scale=1)

        uhh, umm, uss = utc_t
        utc_part = "UTC {:02d}:{:02d}:{:02d}".format(uhh, umm, uss)
        if suffix:
            utc_part = "{} {}".format(suffix, utc_part)
        oled.text(utc_part[:21], 0, 34)
    else:
        draw_scaled_text("LOC ", 0, 18, scale=1)
        draw_scaled_text("--:--:--", 32, 18, scale=1)
        oled.text("Syncing RYS352A...", 0, 34)

    oled.hline(0, 46, WIDTH, 1)

    used = gps_state["sats_used"]
    seen = gps_state["sats_in_view"]
    sat_line = "SATS {}/{}".format(
        used if used is not None else "-",
        seen if seen is not None else "-",
    )
    oled.text(sat_line[:21], 0, 52)

    oled.show()


# --- Main Loop ---
gps_state = {
    "utc_time": None,
    "lat": None,
    "lon": None,
    "elevation_m": None,
    "fix_quality": 0,
    "rmc_valid": False,
    "sats_used": None,
    "sats_in_view": None,
    "gsv_by_constellation": {},
    "tz_info": None,
    "tz_offset_hours": FALLBACK_TZ_OFFSET_HOURS,
}

last_rendered_sec = None

while True:
    poll_gps(gps_state)

    utc_t = gps_state["utc_time"]
    current_sec = utc_t[2] if utc_t else -1

    if current_sec != last_rendered_sec:
        last_rendered_sec = current_sec
        render_clock(gps_state)

    poll_gps(gps_state)
    time.sleep_ms(20)