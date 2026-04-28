"""
bharatpin/core.py
-----------------
Primary lookup functions — all O(1) dict lookups after first load.
"""

from __future__ import annotations
from typing import Optional
from bharatpin._loader import (
    Record, _ensure_loaded,
    _PIN_INDEX, _STATE_IDX, _DISTRICT_IDX, _AREA_IDX,
)


def _best(records: list[Record]) -> Record:
    return min(records, key=lambda r: r.type_rank)

def _to_dicts(records: list[Record]) -> list[dict]:
    return [r.to_dict() for r in records]

def _validate_pincode(pincode) -> str:
    pin = str(pincode).strip()
    if not pin.isdigit() or len(pin) != 6:
        raise ValueError(f"Invalid pincode '{pin}'. Must be exactly 6 digits.")
    return pin


# ── Pincode lookups ────────────────────────────────────────────────────────────

def get_pincode_info(pincode) -> dict | None:
    """
    Full info for a pincode — best office + all_offices list.

    Examples
    --------
    >>> get_pincode_info("360001")
    {'pincode': '360001', 'area': 'Rajkot', 'state': 'Gujarat', ...}
    """
    _ensure_loaded()
    pin = _validate_pincode(pincode)
    records = _PIN_INDEX.get(pin)
    if not records:
        return None
    best   = _best(records)
    result = best.to_dict()
    result["all_offices"] = _to_dicts(sorted(records, key=lambda r: r.type_rank))
    return result


def get_offices(pincode) -> list[dict]:
    """All post offices for a pincode sorted HO → SO → BO."""
    _ensure_loaded()
    pin = _validate_pincode(pincode)
    return _to_dicts(sorted(_PIN_INDEX.get(pin, []), key=lambda r: r.type_rank))


def get_delivery_offices(pincode) -> list[dict]:
    """Only Delivery (not Non Delivery) offices for a pincode."""
    _ensure_loaded()
    pin = _validate_pincode(pincode)
    return _to_dicts(sorted(
        [r for r in _PIN_INDEX.get(pin, []) if r.delivery == "Delivery"],
        key=lambda r: r.type_rank,
    ))


def get_state(pincode) -> Optional[str]:
    """State name for a pincode, or None."""
    _ensure_loaded()
    records = _PIN_INDEX.get(_validate_pincode(pincode))
    return _best(records).state if records else None


def get_district(pincode) -> Optional[str]:
    """District name for a pincode, or None."""
    _ensure_loaded()
    records = _PIN_INDEX.get(_validate_pincode(pincode))
    return _best(records).district if records else None


def get_area(pincode) -> Optional[str]:
    """
    Primary area name (cleaned officename, suffix stripped) for a pincode.

    Examples
    --------
    >>> get_area("360001")
    'Rajkot'
    """
    _ensure_loaded()
    records = _PIN_INDEX.get(_validate_pincode(pincode))
    return _best(records).area if records else None


def get_all_areas(pincode) -> list[str]:
    """
    All unique area/locality names covered by a pincode.

    A single pincode often covers many villages, towns, and localities.
    This returns every distinct area name, sorted alphabetically.

    Examples
    --------
    >>> get_all_areas("360001")
    ['Rajkot', 'Rajkot City', 'Rajkot D H College', 'Rajkot Jn Plot', ...]

    >>> len(get_all_areas("345001"))   # a pincode with 119 localities
    119
    """
    _ensure_loaded()
    records = _PIN_INDEX.get(_validate_pincode(pincode), [])
    return sorted({r.area for r in records if r.area})


def get_all_offices_info(pincode) -> list[dict]:
    """
    Detailed list of every post office under a pincode.

    Each item has: officename, area, officetype, delivery,
                   district, state, latitude, longitude.
    Sorted HO → SO → BO.

    Examples
    --------
    >>> get_all_offices_info("360001")
    [{'officename': 'Rajkot HO', 'officetype': 'HO', ...}, ...]
    """
    _ensure_loaded()
    pin     = _validate_pincode(pincode)
    records = _PIN_INDEX.get(pin, [])
    return _to_dicts(sorted(records, key=lambda r: r.type_rank))


# ── Reverse lookups ────────────────────────────────────────────────────────────

def get_pincodes_by_area(area: str) -> list[str]:
    """All pincodes for an exact area name (case-insensitive)."""
    _ensure_loaded()
    return sorted({r.pincode for r in _AREA_IDX.get(area.strip().lower(), [])})


def get_pincodes_by_district(district: str) -> list[str]:
    """All unique pincodes in a district (sorted)."""
    _ensure_loaded()
    return sorted({r.pincode for r in _DISTRICT_IDX.get(district.strip().lower(), [])})


def get_pincodes_by_state(state: str) -> list[str]:
    """All unique pincodes in a state (sorted)."""
    _ensure_loaded()
    return sorted({r.pincode for r in _STATE_IDX.get(state.strip().lower(), [])})


def get_districts_by_state(state: str) -> list[str]:
    """All unique district names in a state (sorted)."""
    _ensure_loaded()
    return sorted({r.district for r in _STATE_IDX.get(state.strip().lower(), [])})


def get_all_states() -> list[str]:
    """Sorted list of all state/UT names in the dataset."""
    _ensure_loaded()
    return sorted({r.state for recs in _PIN_INDEX.values() for r in recs})


def get_all_districts() -> list[str]:
    """Sorted list of all district names."""
    _ensure_loaded()
    return sorted(_DISTRICT_IDX.keys())


# ── Statistics ─────────────────────────────────────────────────────────────────

def get_stats() -> dict:
    """
    Dataset statistics.

    Examples
    --------
    >>> get_stats()
    {'total_records': 165627, 'unique_pincodes': 19586, 'states': 37, ...}
    """
    _ensure_loaded()
    from bharatpin._loader import _GEO_INDEX
    all_recs = [r for recs in _PIN_INDEX.values() for r in recs]
    return {
        "total_records":   len(all_recs),
        "unique_pincodes": len(_PIN_INDEX),
        "states":          len(_STATE_IDX),
        "districts":       len(_DISTRICT_IDX),
        "area_names":      len(_AREA_IDX),
        "geo_indexed":     len(_GEO_INDEX),
        "office_types": {
            "HO": sum(1 for r in all_recs if r.officetype == "HO"),
            "SO": sum(1 for r in all_recs if r.officetype == "SO"),
            "BO": sum(1 for r in all_recs if r.officetype == "BO"),
        },
    }
