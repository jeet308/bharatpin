"""
bharatpin/_loader.py
--------------------
Singleton dataset loader with lazy initialisation.

The CSV is read exactly once per process, on first access.
All downstream modules import the indexes from here — never re-parse.

Indexes built
-------------
_PIN_INDEX      : pincode → list[Record]
_STATE_IDX      : state_lower → list[Record]
_DISTRICT_IDX   : district_lower → list[Record]
_AREA_IDX       : area_lower → list[Record]
_GEO_INDEX      : list[(lat, lng, pincode, area, district, state)]
                  — only entries that have valid coordinates
"""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from typing import Optional

# ── Data record ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Record:
    pincode:    str
    officename: str
    area:       str          # cleaned officename (no B.O / S.O suffix)
    officetype: str          # HO | SO | BO
    delivery:   str          # Delivery | Non Delivery
    district:   str
    state:      str
    division:   str
    region:     str
    circle:     str
    latitude:   Optional[float]
    longitude:  Optional[float]

    # ── Convenience ───────────────────────────────────────────────────────────
    @property
    def has_coords(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    @property
    def type_rank(self) -> int:
        """HO=0 (best), SO=1, BO=2 — used for sorting."""
        return {"HO": 0, "SO": 1, "BO": 2}.get(self.officetype, 3)

    def to_dict(self) -> dict:
        return {
            "pincode":    self.pincode,
            "officename": self.officename,
            "area":       self.area,
            "officetype": self.officetype,
            "delivery":   self.delivery,
            "district":   self.district,
            "state":      self.state,
            "division":   self.division,
            "region":     self.region,
            "circle":     self.circle,
            "latitude":   self.latitude,
            "longitude":  self.longitude,
        }


# ── Lazy loader ────────────────────────────────────────────────────────────────

_DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "pincodes.csv")

_PIN_INDEX:    dict[str, list[Record]] = {}
_STATE_IDX:    dict[str, list[Record]] = {}
_DISTRICT_IDX: dict[str, list[Record]] = {}
_AREA_IDX:     dict[str, list[Record]] = {}
_GEO_INDEX:    list[tuple]             = []   # (lat, lng, pincode, area, district, state)

_loaded = False


def _parse_float(v: str) -> Optional[float]:
    try:
        f = float(v)
        return f if f != 0.0 else None
    except (ValueError, TypeError):
        return None


def _ensure_loaded() -> None:
    global _loaded
    if _loaded:
        return
    _load()
    _loaded = True


def _load() -> None:
    """Parse CSV and populate all indexes. Called at most once."""
    with open(_DATA_FILE, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            lat = _parse_float(row.get("latitude", ""))
            lng = _parse_float(row.get("longitude", ""))

            rec = Record(
                pincode    = row["pincode"].strip(),
                officename = row["officename"].strip(),
                area       = row["area"].strip(),
                officetype = row["officetype"].strip(),
                delivery   = row["delivery"].strip(),
                district   = row["district"].strip(),
                state      = row["state"].strip(),
                division   = row.get("division", "").strip(),
                region     = row.get("region", "").strip(),
                circle     = row.get("circle", "").strip(),
                latitude   = lat,
                longitude  = lng,
            )

            _PIN_INDEX.setdefault(rec.pincode, []).append(rec)
            _STATE_IDX.setdefault(rec.state.lower(), []).append(rec)
            _DISTRICT_IDX.setdefault(rec.district.lower(), []).append(rec)
            _AREA_IDX.setdefault(rec.area.lower(), []).append(rec)

            if rec.has_coords:
                _GEO_INDEX.append((rec.latitude, rec.longitude,
                                   rec.pincode, rec.area,
                                   rec.district, rec.state))
