"""
bharatpin/geo.py
----------------
Pure-Python geospatial utilities.

Implements:
  • Haversine great-circle distance
  • Nearby pincode search within radius
  • Coordinate retrieval

Zero external dependencies.
"""

from __future__ import annotations

import math
from typing import Optional

from bharatpin._loader import (
    Record, _ensure_loaded,
    _PIN_INDEX, _GEO_INDEX,
)


# ── Haversine ──────────────────────────────────────────────────────────────────

_EARTH_RADIUS_KM = 6371.0


def _haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """
    Return the great-circle distance in kilometres between two points.
    Both inputs are decimal degrees.
    """
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (math.sin(d_lat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(d_lng / 2) ** 2)
    return _EARTH_RADIUS_KM * 2 * math.asin(math.sqrt(min(a, 1.0)))


# ── Internal helpers ───────────────────────────────────────────────────────────

def _validate_pincode(pincode) -> str:
    pin = str(pincode).strip()
    if not pin.isdigit() or len(pin) != 6:
        raise ValueError(f"Invalid pincode '{pin}'.")
    return pin


def _best_coords(pin: str) -> Optional[tuple[float, float]]:
    """Return (lat, lng) for the best record of a pincode with coordinates."""
    records = _PIN_INDEX.get(pin, [])
    for r in sorted(records, key=lambda r: r.type_rank):
        if r.has_coords:
            return r.latitude, r.longitude
    return None


# ── Public API ─────────────────────────────────────────────────────────────────

def get_coordinates(pincode) -> Optional[dict]:
    """
    Return GPS coordinates for a pincode.

    Returns
    -------
    dict  with keys ``lat`` and ``lng`` (float), or None if unavailable.

    Examples
    --------
    >>> get_coordinates("360001")
    {'lat': 22.298, 'lng': 70.7972}
    """
    _ensure_loaded()
    pin = _validate_pincode(pincode)
    coords = _best_coords(pin)
    if coords is None:
        return None
    return {"lat": coords[0], "lng": coords[1]}


def calculate_distance(pincode1, pincode2) -> Optional[float]:
    """
    Return straight-line distance (km, 2 d.p.) between two pincodes.

    Returns None if coordinates are unavailable for either pincode.

    Examples
    --------
    >>> calculate_distance("360001", "110001")
    1077.42
    """
    _ensure_loaded()
    p1 = _validate_pincode(pincode1)
    p2 = _validate_pincode(pincode2)
    c1 = _best_coords(p1)
    c2 = _best_coords(p2)
    if c1 is None or c2 is None:
        return None
    return round(_haversine(c1[0], c1[1], c2[0], c2[1]), 2)


def find_nearby(pincode, radius_km: float = 10.0,
                state: str | None = None) -> list[dict]:
    """
    Return all unique pincodes within *radius_km* of *pincode*.

    Parameters
    ----------
    pincode   : Centre pincode (str or int)
    radius_km : Search radius in kilometres (default 10)
    state     : Optional — filter results to a specific state

    Returns
    -------
    list[dict]  sorted by distance (nearest first), each item containing:
        pincode, area, district, state, distance_km, latitude, longitude

    Examples
    --------
    >>> find_nearby("360001", radius_km=15)
    [{'pincode': '360020', 'distance_km': 4.31, ...}, ...]

    >>> find_nearby("360001", radius_km=50, state="Gujarat")
    [...]
    """
    _ensure_loaded()
    pin = _validate_pincode(pincode)
    origin = _best_coords(pin)
    if origin is None:
        raise ValueError(
            f"No coordinates available for pincode {pin}. "
            "Cannot perform nearby search."
        )
    lat0, lng0 = origin

    # Bounding box pre-filter (fast, avoids full scan for large radii)
    lat_delta = radius_km / _EARTH_RADIUS_KM * (180 / math.pi)
    lng_delta = lat_delta / math.cos(math.radians(lat0))

    seen: dict[str, dict] = {}          # pincode → best result

    for (lat, lng, p, area, district, st) in _GEO_INDEX:
        if p == pin:
            continue
        if state and st.lower() != state.lower():
            continue
        # Quick bounding-box reject
        if abs(lat - lat0) > lat_delta or abs(lng - lng0) > lng_delta:
            continue
        dist = round(_haversine(lat0, lng0, lat, lng), 2)
        if dist > radius_km:
            continue
        # Keep nearest entry per pincode
        if p not in seen or dist < seen[p]["distance_km"]:
            seen[p] = {
                "pincode":     p,
                "area":        area,
                "district":    district,
                "state":       st,
                "distance_km": dist,
                "latitude":    lat,
                "longitude":   lng,
            }

    return sorted(seen.values(), key=lambda x: x["distance_km"])
