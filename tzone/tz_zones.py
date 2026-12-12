# -*- coding: utf-8 -*-
"""
Script Name: tz_zones.py
Description: JSON-backed time zone lookup for CONUS, Alaska, and Hawaii
             based on latitude and longitude.
Author: Matt Eckelman
Created: 2026-12-12
Usage: Import into MicroPython or CPython scripts
"""

import json

# JSON-encoded rules for CONUS, Alaska, and Hawaii only.
# More specific (narrower) boxes are placed before broader state/region boxes
# so the first matching box wins.
# Note: `utc_offset` is standard offset; `dst_offset` is used when `dst_active=True`
# (except zones that do not observe DST, such as Hawaii and most of Arizona).
TZ_RULES_JSON = """
{
  "regions": [
    {
      "name": "HI",
      "tz_name": "HST",
      "utc_offset": -10,
      "dst_offset": -10,
      "observes_dst": false,
      "lat_min": 18.8,
      "lat_max": 28.5,
      "lon_min": -179.0,
      "lon_max": -154.5
    },
    {
      "name": "AK_Aleutian_West",
      "tz_name": "HDT",
      "utc_offset": -10,
      "dst_offset": -9,
      "observes_dst": true,
      "lat_min": 51.0,
      "lat_max": 55.5,
      "lon_min": -180.0,
      "lon_max": -165.0
    },
    {
      "name": "AK_Main",
      "tz_name": "AKDT",
      "utc_offset": -9,
      "dst_offset": -8,
      "observes_dst": true,
      "lat_min": 51.0,
      "lat_max": 72.0,
      "lon_min": -180.0,
      "lon_max": -129.9
    },
    {
      "name": "CONUS_AZ_NoDST",
      "tz_name": "MST",
      "utc_offset": -7,
      "dst_offset": -7,
      "observes_dst": false,
      "lat_min": 31.3,
      "lat_max": 37.0,
      "lon_min": -114.85,
      "lon_max": -109.04
    },
    {
      "name": "CONUS_Pacific",
      "tz_name": "PDT",
      "utc_offset": -8,
      "dst_offset": -7,
      "observes_dst": true,
      "lat_min": 24.4,
      "lat_max": 49.5,
      "lon_min": -125.0,
      "lon_max": -114.0
    },
    {
      "name": "CONUS_Mountain",
      "tz_name": "MDT",
      "utc_offset": -7,
      "dst_offset": -6,
      "observes_dst": true,
      "lat_min": 24.4,
      "lat_max": 49.5,
      "lon_min": -114.0,
      "lon_max": -102.0
    },
    {
      "name": "CONUS_Central",
      "tz_name": "CDT",
      "utc_offset": -6,
      "dst_offset": -5,
      "observes_dst": true,
      "lat_min": 24.4,
      "lat_max": 49.5,
      "lon_min": -102.0,
      "lon_max": -84.8
    },
    {
      "name": "CONUS_Eastern",
      "tz_name": "EDT",
      "utc_offset": -5,
      "dst_offset": -4,
      "observes_dst": true,
      "lat_min": 24.4,
      "lat_max": 49.5,
      "lon_min": -84.8,
      "lon_max": -66.8
    }
  ]
}
"""

TZ_DATA = json.loads(TZ_RULES_JSON)


def lookup_timezone(lat, lon, dst_active: bool = False):
    """
    Return a dict with region, tz_name, and offset_hours for (lat, lon)
    within CONUS, Alaska, or Hawaii, or None if outside those regions.
    """
    if lat is None or lon is None:
        return None

    for box in TZ_DATA["regions"]:
        if (
            box["lat_min"] <= lat <= box["lat_max"]
            and box["lon_min"] <= lon <= box["lon_max"]
        ):
            if dst_active and box["observes_dst"]:
                offset = box["dst_offset"]
            else:
                offset = box["utc_offset"]

            return {
                "region": box["name"],
                "tz_name": box["tz_name"],
                "offset_hours": offset,
            }

    return None