"""
bharatpin/tier.py
-----------------
City tier classification — India 2024.

How classification works
------------------------
1. Custom runtime overrides (set_custom_tiers)
2. District name exact match  — most reliable, avoids GPO/SO name variants
3. Area name keyword scan     — catches cases where district is generic
4. Falls back to Tier 3

Why district-first?
-------------------
Area names in the dataset are post-office names like "Mumbai GPO",
"Bengaluru G.P.O.", "Ahmedabad GPO" — not clean city names.
District names like "Mumbai", "Bengaluru Urban", "Ahmadabad" are
consistent and reliable for classification.
"""

from __future__ import annotations

from bharatpin._loader import _ensure_loaded, _PIN_INDEX
from bharatpin.core    import _best


# ── Tier 1 — 8 major metros ────────────────────────────────────────────────────
# Matched against district name (lowercase)

_TIER_1_DISTRICTS = frozenset({
    # Delhi
    "new delhi", "delhi", "central delhi", "east delhi", "north delhi",
    "south delhi", "west delhi", "north east delhi", "north west delhi",
    "south east delhi", "south west delhi", "shahdara",
    # Mumbai
    "mumbai", "mumbai suburban",
    # Bengaluru
    "bengaluru urban", "bengaluru rural", "bangalore urban", "bangalore rural",
    # Hyderabad
    "hyderabad", "ranga reddy", "medchal malkajgiri",
    # Ahmedabad
    "ahmadabad", "ahmedabad",
    # Chennai
    "chennai",
    # Kolkata
    "kolkata", "howrah",
    # Pune
    "pune",
})

# ── Tier 2 — State capitals + major cities ─────────────────────────────────────
# All matched against district name (lowercase)

_TIER_2_DISTRICTS = frozenset({
    # Rajasthan
    "jaipur", "jodhpur", "kota", "ajmer", "bikaner", "udaipur",
    # UP
    "lucknow", "kanpur nagar", "kanpur dehat", "agra", "varanasi",
    "prayagraj", "meerut", "ghaziabad", "gautam buddha nagar",  # noida
    "bareilly", "moradabad", "aligarh", "gorakhpur", "saharanpur",
    "muzaffarnagar", "shahjahanpur", "firozabad", "mathura",
    # Maharashtra
    "nagpur", "thane", "nashik", "aurangabad", "solapur", "kolhapur",
    "amravati", "nanded", "sangli", "satara", "ahmednagar", "dhule",
    "latur", "chandrapur", "navi mumbai",
    # Gujarat
    "surat", "vadodara", "rajkot", "bhavnagar", "jamnagar", "junagadh",
    "gandhinagar", "anand", "mehsana",
    # Karnataka
    "mysuru", "mangaluru", "hubballi dharwad", "belagavi", "kalaburagi",
    "ballari", "vijayapura", "davangere", "shivamogga", "tumakuru",
    "udupi", "Hassan",
    # Tamil Nadu
    "coimbatore", "madurai", "tiruchirappalli", "salem", "tirunelveli",
    "tiruppur", "vellore", "thoothukudi", "erode", "thanjavur",
    "kancheepuram", "dindigul",
    # Telangana / AP
    "warangal", "karimnagar", "nizamabad", "khammam", "nalgonda",
    "visakhapatnam", "vijayawada", "guntur", "kurnool", "kakinada",
    "nellore", "rajahmundry", "tirupati", "kadapa", "anantapur",
    # West Bengal
    "north 24 parganas", "south 24 parganas", "bardhaman",
    "murshidabad", "nadia", "darjeeling", "jalpaiguri", "siliguri",
    "durgapur", "asansol",
    # Bihar
    "patna", "gaya", "muzaffarpur", "bhagalpur", "darbhanga",
    "purnia", "begusarai",
    # Madhya Pradesh
    "bhopal", "indore", "jabalpur", "gwalior", "ujjain", "rewa",
    "sagar", "satna", "ratlam",
    # Odisha
    "bhubaneswar", "cuttack", "khorda", "ganjam", "sambalpur",
    "sundargarh", "berhampur",
    # Kerala
    "thiruvananthapuram", "ernakulam", "kozhikode", "thrissur",
    "kollam", "palakkad", "alappuzha", "malappuram", "kannur",
    # Punjab
    "ludhiana", "amritsar", "jalandhar", "patiala", "bathinda",
    "mohali", "gurdaspur",
    # Haryana
    "gurugram", "faridabad", "gurgaon", "ambala", "hisar", "rohtak",
    "panipat", "sonipat", "karnal", "yamunanagar",
    # Jharkhand
    "ranchi", "dhanbad", "bokaro", "jamshedpur", "east singhbhum",
    # Chhattisgarh
    "raipur", "bilaspur", "durg", "bhilai",
    # Assam
    "kamrup", "kamrup metropolitan", "dibrugarh", "jorhat", "silchar",
    # Uttarakhand
    "dehradun", "haridwar", "nainital", "udham singh nagar",
    # Himachal Pradesh
    "shimla", "kangra", "mandi", "solan",
    # J&K / Ladakh
    "jammu", "srinagar", "udhampur",
    # Goa
    "north goa", "south goa",
    # State capitals (NE + small states)
    "imphal east", "imphal west", "aizawl", "kohima", "east khasi hills",
    "itanagar", "gangtok", "agartala", "west tripura",
    # Chandigarh
    "chandigarh",
    # Puducherry
    "puducherry",
})

# ── Area keyword fallback ──────────────────────────────────────────────────────
# Only used when district lookup misses. Catches GPO name variants.

_TIER_1_AREA_KEYWORDS = frozenset({
    "mumbai", "delhi", "new delhi", "bengaluru", "bangalore",
    "hyderabad", "ahmedabad", "chennai", "kolkata", "calcutta", "pune",
})

_TIER_2_AREA_KEYWORDS = frozenset({
    "rajkot", "surat", "vadodara", "jaipur", "lucknow", "kanpur",
    "nagpur", "visakhapatnam", "vizag", "indore", "bhopal", "patna",
    "ghaziabad", "ludhiana", "agra", "nashik", "faridabad", "meerut",
    "varanasi", "aurangabad", "amritsar", "prayagraj", "allahabad",
    "ranchi", "howrah", "coimbatore", "jabalpur", "gwalior",
    "vijayawada", "jodhpur", "madurai", "raipur", "kota", "chandigarh",
    "guwahati", "solapur", "hubballi", "hubli", "tiruchirappalli",
    "trichy", "bareilly", "moradabad", "mysuru", "mysore", "gurugram",
    "gurgaon", "aligarh", "jalandhar", "bhubaneswar", "salem",
    "warangal", "thiruvananthapuram", "trivandrum", "guntur",
    "gorakhpur", "bikaner", "noida", "amravati", "jamshedpur",
    "bhilai", "cuttack", "kochi", "ernakulam", "cochin", "dehradun",
    "durgapur", "asansol", "nanded", "kolhapur", "ajmer", "kalaburagi",
    "gulbarga", "jamnagar", "ujjain", "siliguri", "jhansi", "nellore",
    "jammu", "belagavi", "belgaum", "tiruppur", "gaya", "udaipur",
    "davangere", "kozhikode", "calicut", "akola", "kurnool", "bokaro",
    "rajahmundry", "ballari", "bellary", "patiala", "agartala",
    "bhagalpur", "muzaffarpur", "latur", "dhule", "rohtak",
    "muzaffarnagar", "erode", "panipat", "mathura", "kollam", "kadapa",
    "bilaspur", "shahjahanpur", "shivamogga", "shimoga", "chandrapur",
    "junagadh", "thrissur", "alwar", "kakinada", "nizamabad",
    "parbhani", "tumakuru", "tumkur", "hisar", "khammam", "karimnagar",
    "bathinda", "firozabad", "navi mumbai", "kalyan", "dombivli",
    "ulhasnagar", "bhiwandi", "sangli", "satara", "ahmednagar",
    "rourkela", "sambalpur", "berhampur", "brahmapur", "imphal",
    "aizawl", "kohima", "shillong", "itanagar", "gangtok", "panaji",
    "puducherry", "pondicherry", "shimla", "simla", "dehradun",
    "srinagar", "jammu", "amritsar", "ludhiana",
})

# ── Runtime overrides ──────────────────────────────────────────────────────────

_CUSTOM_TIERS: dict[str, int] = {}


def set_custom_tiers(overrides: dict[str, int]) -> None:
    """
    Override tier for specific area or district names at runtime.

    Parameters
    ----------
    overrides : dict  area/district name (case-insensitive) → tier int (1, 2, or 3)

    Examples
    --------
    >>> set_custom_tiers({"Surat": 1, "Rajkot": 2, "Wankaner": 3})
    >>> set_custom_tiers({})   # reset all overrides
    """
    global _CUSTOM_TIERS
    _CUSTOM_TIERS = {k.lower().strip(): int(v) for k, v in overrides.items()}


# ── Classification ─────────────────────────────────────────────────────────────

def _area_keyword_tier(area: str) -> int:
    a = area.lower()
    for kw in _TIER_1_AREA_KEYWORDS:
        if kw in a:
            return 1
    for kw in _TIER_2_AREA_KEYWORDS:
        if kw in a:
            return 2
    return 3


def _classify(area: str, district: str) -> tuple[int, bool]:
    """
    Return (tier, is_custom).

    Priority order
    --------------
    1. Custom override on area key
    2. Custom override on district key
    3. District exact match (Tier 1 set)
    4. District exact match (Tier 2 set)
    5. Area keyword scan (Tier 1)
    6. Area keyword scan (Tier 2)
    7. Default → Tier 3
    """
    area_key     = area.lower().strip()
    district_key = district.lower().strip()

    # 1 & 2 — custom overrides
    if area_key in _CUSTOM_TIERS:
        return _CUSTOM_TIERS[area_key], True
    if district_key in _CUSTOM_TIERS:
        return _CUSTOM_TIERS[district_key], True

    # 3 — district Tier 1
    if district_key in _TIER_1_DISTRICTS:
        return 1, False

    # 4 — district Tier 2
    if district_key in _TIER_2_DISTRICTS:
        return 2, False

    # 5 & 6 — area keyword fallback
    tier = _area_keyword_tier(area_key)
    return tier, False


# ── Public API ─────────────────────────────────────────────────────────────────

_TIER_LABELS = {
    1: "Tier 1 (Metro)",
    2: "Tier 2 (Major City)",
    3: "Tier 3 (Town / Rural)",
}


def get_city_tier(pincode) -> dict:
    """
    Return city tier classification for a pincode.

    Uses the best office record (HO → SO → BO priority).
    Classification is based on district name first (most reliable),
    then falls back to area name keyword scan.

    Returns
    -------
    dict with keys:
        tier       int    — 1, 2, or 3
        label      str    — human-readable label
        area       str    — primary area name
        district   str
        state      str
        pincode    str
        custom     bool   — True if overridden via set_custom_tiers()

    Raises
    ------
    ValueError  — invalid pincode format
    KeyError    — pincode not in dataset

    Examples
    --------
    >>> get_city_tier("400001")
    {'tier': 1, 'label': 'Tier 1 (Metro)', 'district': 'Mumbai', ...}

    >>> get_city_tier("380001")
    {'tier': 1, 'label': 'Tier 1 (Metro)', 'district': 'Ahmadabad', ...}

    >>> get_city_tier("360001")
    {'tier': 2, 'label': 'Tier 2 (Major City)', 'district': 'Rajkot', ...}

    >>> get_city_tier("363621")
    {'tier': 3, 'label': 'Tier 3 (Town / Rural)', ...}
    """
    _ensure_loaded()

    pin = str(pincode).strip()
    if not pin.isdigit() or len(pin) != 6:
        raise ValueError(f"Invalid pincode '{pin}'. Must be 6 digits.")

    records = _PIN_INDEX.get(pin)
    if not records:
        raise KeyError(f"Pincode '{pin}' not found in dataset.")

    best        = _best(records)
    tier, custom = _classify(best.area, best.district)

    return {
        "tier":     tier,
        "label":    _TIER_LABELS[tier],
        "area":     best.area,
        "district": best.district,
        "state":    best.state,
        "pincode":  best.pincode,
        "custom":   custom,
    }
