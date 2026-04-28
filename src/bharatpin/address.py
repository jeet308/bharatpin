"""
bharatpin/address.py
--------------------
Address intelligence: validation and correction suggestions.

Handles
-------
• Pincode + district + state consistency check
• Mismatched state/district for a correct pincode
• Typo-corrected suggestions for wrong combinations
• Duplicate area names across different states
"""

from __future__ import annotations

from typing import Optional
from bharatpin._loader import _ensure_loaded, _PIN_INDEX
from bharatpin.core    import _best


def validate_address(
    pincode,
    district: Optional[str] = None,
    state:    Optional[str] = None,
) -> dict:
    """
    Validate whether a pincode/district/state combination is consistent.

    Parameters
    ----------
    pincode  : 6-digit PIN code
    district : Optional district name to cross-check
    state    : Optional state name to cross-check

    Returns
    -------
    dict with keys:
        valid          (bool)  — True only if all provided fields match
        pincode_found  (bool)
        district_match (bool | None)  — None if district not provided
        state_match    (bool | None)  — None if state not provided
        actual         (dict)  — what the database says (always present)
        message        (str)

    Examples
    --------
    >>> validate_address("380001", district="Ahmedabad", state="Gujarat")
    {'valid': True, ...}

    >>> validate_address("380001", state="Maharashtra")
    {'valid': False, 'state_match': False,
     'actual': {'state': 'Gujarat', 'district': 'Ahmedabad'}, ...}
    """
    _ensure_loaded()
    
    pin = str(pincode).strip()
    if not pin.isdigit() or len(pin) != 6:
        return {
            "valid":          False,
            "pincode_found":  False,
            "district_match": None,
            "state_match":    None,
            "actual":         None,
            "message":        f"Invalid pincode format: '{pin}'. Must be 6 digits.",
        }

    records = _PIN_INDEX.get(pin)
    if not records:
        return {
            "valid":          False,
            "pincode_found":  False,
            "district_match": None,
            "state_match":    None,
            "actual":         None,
            "message":        f"Pincode '{pin}' not found in database.",
        }

    best = _best(records)
    actual = {
        "pincode":  best.pincode,
        "area":     best.area,
        "district": best.district,
        "state":    best.state,
    }

    state_match    = None
    district_match = None

    if state is not None:
        state_match = state.strip().lower() == best.state.lower()

    if district is not None:
        district_match = district.strip().lower() == best.district.lower()

    valid = not (state_match is False or district_match is False)

    parts = []
    if state_match is False:
        parts.append(
            f"state mismatch: got '{state}', expected '{best.state}'"
        )
    if district_match is False:
        parts.append(
            f"district mismatch: got '{district}', expected '{best.district}'"
        )
    message = "Address is valid." if valid else "Invalid: " + "; ".join(parts)

    return {
        "valid":          valid,
        "pincode_found":  True,
        "district_match": district_match,
        "state_match":    state_match,
        "actual":         actual,
        "message":        message,
    }


def suggest_correction(
    pincode=None,
    area:     Optional[str] = None,
    district: Optional[str] = None,
    state:    Optional[str] = None,
    top_n:    int           = 3,
) -> list[dict]:
    """
    Suggest the closest matching address combinations for partially
    wrong or ambiguous inputs.

    At least one of pincode, area, district, or state must be provided.

    Returns
    -------
    list[dict]  — up to top_n ranked suggestions, each with:
        pincode, area, district, state, confidence (0-1)

    Examples
    --------
    >>> suggest_correction(pincode="380001", state="Maharashtra")
    [{'pincode': '380001', 'state': 'Gujarat', 'confidence': 1.0, ...}]

    >>> suggest_correction(area="Rajkot")
    [{'pincode': '360001', 'area': 'Rajkot H.O', 'state': 'Gujarat', ...}]
    """
    _ensure_loaded()
    from bharatpin.search import search_area, _score

    suggestions = []

    # If pincode given, correct the state/district
    if pincode is not None:
        pin = str(pincode).strip()
        records = _PIN_INDEX.get(pin, [])
        if records:
            for rec in sorted(records, key=lambda r: r.type_rank)[:top_n]:
                confidence = 1.0
                if state and rec.state.lower() != state.strip().lower():
                    confidence *= 0.5
                if district and rec.district.lower() != district.strip().lower():
                    confidence *= 0.7
                suggestions.append({
                    "pincode":    rec.pincode,
                    "area":       rec.area,
                    "district":   rec.district,
                    "state":      rec.state,
                    "confidence": round(confidence, 2),
                })
            return suggestions[:top_n]

    # If area given, fuzzy search
    if area:
        results = search_area(area, state=state, district=district, top_n=top_n)
        return [
            {
                "pincode":    r["pincode"],
                "area":       r["area"],
                "district":   r["district"],
                "state":      r["state"],
                "confidence": r["score"],
            }
            for r in results
        ]

    return []
