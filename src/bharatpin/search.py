"""
bharatpin/search.py
-------------------
Fuzzy and partial search — zero external dependencies.

Strategy (fastest-first cascade)
---------------------------------
1. Alias resolution    — historical/alternate/typo names → canonical + preferred state
2. Exact match         — O(1) dict lookup
3. Prefix match        — startswith scan
4. Substring match     — query anywhere in area name
5. Token intersection  — word-level overlap score
6. Trigram similarity  — character-level fuzzy fallback

Ranking factors
---------------
  (a) match quality score  desc
  (b) alias preferred_state bonus — results from the canonical state ranked first
  (c) office type priority HO > SO > BO
  (d) alphabetical area name
"""

from __future__ import annotations
from typing import Optional
from bharatpin._loader import (
    Record, _ensure_loaded,
    _PIN_INDEX, _AREA_IDX, _DISTRICT_IDX, _STATE_IDX,
)


# ── Alias map ──────────────────────────────────────────────────────────────────
# (alias_key_lowercase) → (canonical_search_term, preferred_state | None)
#
# Covers:
#   • Colonial / pre-Independence names  (Bombay, Madras, Calcutta …)
#   • Official name changes              (Bangalore → Bengaluru, Baroda → Vadodara …)
#   • Common misspellings / typos        (Bangalor, Kolkatta, Hydrabad …)
#   • Colloquial short forms             (Vizag, Trichy, Cochin …)
#
# preferred_state ensures the right city wins when the same string
# exists as a small village in other states (e.g. "Simla" exists in
# Haryana, WB, Assam … but the user almost always means Shimla, HP).

_ALIASES: dict[str, tuple[str, str | None]] = {

    # ── Maharashtra ────────────────────────────────────────────────────────────
    "bombay":           ("mumbai",              "Maharashtra"),
    "mombai":           ("mumbai",              "Maharashtra"),
    "mumbay":           ("mumbai",              "Maharashtra"),
    "poona":            ("pune",                "Maharashtra"),
    "puna":             ("pune",                "Maharashtra"),
    "sholapur":         ("solapur",             "Maharashtra"),
    "aurangabad":       ("chhatrapati sambhajinagar", "Maharashtra"),

    # ── Tamil Nadu ─────────────────────────────────────────────────────────────
    "madras":           ("chennai",             "Tamil Nadu"),
    "chenai":           ("chennai",             "Tamil Nadu"),
    "chenna":           ("chennai",             "Tamil Nadu"),
    "trichinopoly":     ("tiruchirappalli",     "Tamil Nadu"),
    "trichy":           ("tiruchirappalli",     "Tamil Nadu"),
    "trichur":          ("thrissur",            "Kerala"),
    "tuticorin":        ("thoothukudi",         "Tamil Nadu"),
    "calicut":          ("kozhikode",           "Kerala"),

    # ── West Bengal ────────────────────────────────────────────────────────────
    "calcutta":         ("kolkata",             "West Bengal"),
    "kolkatta":         ("kolkata",             "West Bengal"),
    "kolkota":          ("kolkata",             "West Bengal"),
    "calcuta":          ("kolkata",             "West Bengal"),

    # ── Karnataka ──────────────────────────────────────────────────────────────
    "bangalore":        ("bengaluru",           "Karnataka"),
    "bangalor":         ("bengaluru",           "Karnataka"),
    "bangaluru":        ("bengaluru",           "Karnataka"),
    "banglaore":        ("bengaluru",           "Karnataka"),
    "banglore":         ("bengaluru",           "Karnataka"),
    "bengalore":        ("bengaluru",           "Karnataka"),
    "mysore":           ("mysuru",              "Karnataka"),
    "mysuru":           ("mysuru",              "Karnataka"),
    "belgaum":          ("belagavi",            "Karnataka"),
    "gulbarga":         ("kalaburagi",          "Karnataka"),
    "shimoga":          ("shivamogga",          "Karnataka"),
    "hubli":            ("hubballi",            "Karnataka"),
    "hubali":           ("hubballi",            "Karnataka"),
    "bellary":          ("ballari",             "Karnataka"),
    "tumkur":           ("tumakuru",            "Karnataka"),
    "bijapur":          ("vijayapura",          "Karnataka"),
    "hospet":           ("hosapete",            "Karnataka"),
    "davangere":        ("davanagere",          "Karnataka"),
    "mangalore":        ("mangaluru",           "Karnataka"),
    "mangalor":         ("mangaluru",           "Karnataka"),

    # ── Uttar Pradesh ──────────────────────────────────────────────────────────
    "allahabad":        ("prayagraj",           "Uttar Pradesh"),
    "allahabaad":       ("prayagraj",           "Uttar Pradesh"),
    "benares":          ("varanasi",            "Uttar Pradesh"),
    "benaras":          ("varanasi",            "Uttar Pradesh"),
    "kashi":            ("varanasi",            "Uttar Pradesh"),
    "cawnpore":         ("kanpur",              "Uttar Pradesh"),
    "fyzabad":          ("ayodhya",             "Uttar Pradesh"),
    "faizabad":         ("ayodhya",             "Uttar Pradesh"),
    "lucknow":          ("lucknow",             "Uttar Pradesh"),

    # ── Gujarat ────────────────────────────────────────────────────────────────
    "baroda":           ("vadodara",            "Gujarat"),
    "broach":           ("bharuch",             "Gujarat"),
    "ahmedabad":        ("ahmedabad",           "Gujarat"),
    "amdavad":          ("ahmedabad",           "Gujarat"),
    "ahmadabad":        ("ahmedabad",           "Gujarat"),

    # ── Kerala ─────────────────────────────────────────────────────────────────
    "trivandrum":       ("thiruvananthapuram",  "Kerala"),
    "thiruvanantapuram":("thiruvananthapuram",  "Kerala"),
    "cochin":           ("kochi",               "Kerala"),
    "ernakulam":        ("kochi",               "Kerala"),
    "quilon":           ("kollam",              "Kerala"),
    "alleppey":         ("alappuzha",           "Kerala"),
    "alappey":          ("alappuzha",           "Kerala"),
    "thrissur":         ("thrissur",            "Kerala"),

    # ── Andhra Pradesh / Telangana ─────────────────────────────────────────────
    "vizag":            ("visakhapatnam",       "Andhra Pradesh"),
    "waltair":          ("visakhapatnam",       "Andhra Pradesh"),
    "vishakapatnam":    ("visakhapatnam",       "Andhra Pradesh"),
    "visakapatnam":     ("visakhapatnam",       "Andhra Pradesh"),
    "rajahmundry":      ("rajahmundri",         "Andhra Pradesh"),
    "bezwada":          ("vijayawada",          "Andhra Pradesh"),
    "hydrabad":         ("hyderabad",           "Telangana"),
    "hyderbad":         ("hyderabad",           "Telangana"),
    "hydrabad":         ("hyderabad",           "Telangana"),
    "secunderabad":     ("secunderabad",        "Telangana"),

    # ── Rajasthan ──────────────────────────────────────────────────────────────
    "jaipur":           ("jaipur",              "Rajasthan"),
    "jodhpur":          ("jodhpur",             "Rajasthan"),

    # ── Madhya Pradesh ─────────────────────────────────────────────────────────
    "indore":           ("indore",              "Madhya Pradesh"),
    "bhopal":           ("bhopal",              "Madhya Pradesh"),

    # ── Haryana ────────────────────────────────────────────────────────────────
    "gurgaon":          ("gurugram",            "Haryana"),
    "gurgoan":          ("gurugram",            "Haryana"),

    # ── Delhi ──────────────────────────────────────────────────────────────────
    "new delhi":        ("delhi",               "Delhi"),
    "old delhi":        ("delhi",               "Delhi"),
    "dilli":            ("delhi",               "Delhi"),
    "dehli":            ("delhi",               "Delhi"),
    "dilhi":            ("delhi",               "Delhi"),

    # ── Assam ──────────────────────────────────────────────────────────────────
    "gauhati":          ("guwahati",            "Assam"),
    "gawahati":         ("guwahati",            "Assam"),

    # ── Himachal Pradesh ───────────────────────────────────────────────────────
    "simla":            ("shimla",              "Himachal Pradesh"),
    "shimala":          ("shimla",              "Himachal Pradesh"),

    # ── Uttarakhand ────────────────────────────────────────────────────────────
    "dehra dun":        ("dehradun",            "Uttarakhand"),
    "dehradoon":        ("dehradun",            "Uttarakhand"),

    # ── Jammu & Kashmir ────────────────────────────────────────────────────────
    "srinagar":         ("srinagar",            "Jammu & Kashmir"),
    "jammu":            ("jammu",               "Jammu & Kashmir"),

    # ── Odisha ────────────────────────────────────────────────────────────────
    "orissa":           ("odisha",              "Odisha"),
    "bhubaneshwar":     ("bhubaneswar",         "Odisha"),
    "bhuvaneshwar":     ("bhubaneswar",         "Odisha"),

    # ── Punjab ────────────────────────────────────────────────────────────────
    "amritsar":         ("amritsar",            "Punjab"),
    "ludhiana":         ("ludhiana",            "Punjab"),

    # ── North East ────────────────────────────────────────────────────────────
    "shillong":         ("shillong",            "Meghalaya"),
    "imphal":           ("imphal",              "Manipur"),
    "aizawl":           ("aizawl",              "Mizoram"),
    "kohima":           ("kohima",              "Nagaland"),
    "itanagar":         ("itanagar",            "Arunachal Pradesh"),

    # ── Bihar ─────────────────────────────────────────────────────────────────
    "patna":            ("patna",               "Bihar"),

    # ── Jharkhand ─────────────────────────────────────────────────────────────
    "ranchi":           ("ranchi",              "Jharkhand"),
    "jamshedpur":       ("jamshedpur",          "Jharkhand"),
}


# ── Scoring helpers ────────────────────────────────────────────────────────────

def _trigrams(s: str) -> set[str]:
    s = s.lower()
    return {s[i:i+3] for i in range(len(s) - 2)} if len(s) >= 3 else {s}


def _trigram_score(a: str, b: str) -> float:
    ta, tb = _trigrams(a), _trigrams(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def _token_score(query: str, area: str) -> float:
    qt = set(query.lower().split())
    at = set(area.lower().split())
    if not qt:
        return 0.0
    return len(qt & at) / len(qt)


def _score(query: str, area: str) -> float:
    """Composite similarity score [0, 1]."""
    q, a = query.lower().strip(), area.lower().strip()
    if q == a:
        return 1.0
    if a.startswith(q):
        return 0.9
    # Require area to be at least 70% of query length AND ≥5 chars
    # prevents short villages like 'Ben','Banga' matching long queries
    if q.startswith(a) and len(a) >= 5 and len(a) / max(len(q), 1) >= 0.70:
        return 0.9
    if q in a or a in q:
        return 0.8
    tok = _token_score(q, a)
    tri = _trigram_score(q, a)
    return max(tok * 0.75, tri * 0.70)


# ── Alias resolution ───────────────────────────────────────────────────────────

def _resolve_query(query: str) -> tuple[list[str], str | None]:
    """
    Expand query through alias map.

    Returns (queries_to_search, preferred_state).

    Examples
    --------
    "bombay"    → (["bombay", "mumbai"], "Maharashtra")
    "bangalore" → (["bangalore", "bengaluru"], "Karnataka")
    "bangalor"  → (["bangalor", "bengaluru"], "Karnataka")   ← typo covered!
    "rajkot"    → (["rajkot"], None)
    """
    q = query.lower().strip()
    if q in _ALIASES:
        canonical, pref_state = _ALIASES[q]
        queries = [q]
        if canonical != q:
            queries.append(canonical)
        return queries, pref_state
    return [q], None


# ── Core search ────────────────────────────────────────────────────────────────

def search_area(
    name: str,
    *,
    state:     Optional[str] = None,
    district:  Optional[str] = None,
    top_n:     int           = 10,
    min_score: float         = 0.30,
) -> list[dict]:
    """
    Fuzzy / partial search for areas by name.

    Supports
    --------
    • Exact and partial matches
    • Typo tolerance (trigram + token scoring)
    • Historical / alternate city names:
        Bombay → Mumbai        Madras → Chennai
        Calcutta → Kolkata     Bangalore → Bengaluru
        Baroda → Vadodara      Trivandrum → Thiruvananthapuram
        Allahabad → Prayagraj  Simla → Shimla
        Gauhati → Guwahati     Gurgaon → Gurugram  … and 60+ more
    • Common typos:
        Bangalor, Kolkatta, Hydrabad, Mombai, Dehli … all handled
    • Optional state / district filtering

    Parameters
    ----------
    name      : Search query (supports typos, partial names, old city names)
    state     : Optional state filter (case-insensitive)
    district  : Optional district filter (case-insensitive)
    top_n     : Max results (default 10)
    min_score : Minimum similarity threshold 0–1 (default 0.30)

    Returns
    -------
    list[dict] sorted by relevance, each with:
        area, pincode, district, state, officetype, delivery, score

    Examples
    --------
    >>> search_area("bombay")              # old name  → Mumbai results
    >>> search_area("bangalor")            # typo      → Bengaluru results
    >>> search_area("calcutta")            # old name  → Kolkata results
    >>> search_area("rajkot")              # exact
    >>> search_area("mumbai", state="Maharashtra", top_n=5)
    """
    _ensure_loaded()

    query = name.strip()
    if not query:
        return []

    state_f    = state.strip().lower()    if state    else None
    district_f = district.strip().lower() if district else None

    queries_to_try, pref_state = _resolve_query(query)

    # Higher min_score for alias-expanded queries to cut false positives
    alias_min = max(min_score, 0.45)

    candidates: dict[tuple, tuple[float, Record]] = {}

    for q in queries_to_try:
        is_alias_q = (q != query.lower().strip())
        effective_min = alias_min if is_alias_q else min_score

        for area_key, records in _AREA_IDX.items():
            raw_score = _score(q, area_key)
            if raw_score < effective_min:
                continue

            score = raw_score

            # ── State-preference boosting ──────────────────────────────────────
            # When a known alias maps to a preferred state, boost results
            # from that state so they rank above same-named villages elsewhere.
            # e.g. "simla" → prefers HP, so Shimla HP > Simla Haryana
            if pref_state and records:
                if records[0].state.lower() == pref_state.lower():
                    score = min(score + 0.10, 1.0)   # +0.10 boost

            for rec in records:
                if state_f    and rec.state.lower()    != state_f:    continue
                if district_f and rec.district.lower() != district_f: continue

                key = (rec.pincode, area_key)
                existing_score, existing_rec = candidates.get(key, (0, None))
                if score > existing_score or (
                    score == existing_score
                    and existing_rec
                    and rec.type_rank < existing_rec.type_rank
                ):
                    candidates[key] = (score, rec)

    results = []
    for (pin, area_key), (score, rec) in candidates.items():
        results.append({
            "area":       rec.area,
            "pincode":    rec.pincode,
            "district":   rec.district,
            "state":      rec.state,
            "officetype": rec.officetype,
            "delivery":   rec.delivery,
            "circle":     rec.circle,
            "score":      round(score, 3),
        })

    results.sort(key=lambda x: (-x["score"], x["area"]))
    return results[:top_n]


def search_pincode(
    query: str,
    *,
    state:    Optional[str] = None,
    district: Optional[str] = None,
    top_n:    int           = 10,
) -> list[dict]:
    """
    Search by partial pincode prefix or full pincode.

    Examples
    --------
    >>> search_pincode("3600")    # all pincodes starting with 3600
    >>> search_pincode("360001")  # exact
    """
    _ensure_loaded()

    q = query.strip()
    if not q.isdigit():
        raise ValueError(f"Pincode query must be numeric, got: '{q}'")

    state_f    = state.strip().lower()    if state    else None
    district_f = district.strip().lower() if district else None

    results = []
    for pin, records in _PIN_INDEX.items():
        if not pin.startswith(q):
            continue
        best = min(records, key=lambda r: r.type_rank)
        if state_f    and best.state.lower()    != state_f:    continue
        if district_f and best.district.lower() != district_f: continue
        results.append({
            "pincode":    best.pincode,
            "area":       best.area,
            "district":   best.district,
            "state":      best.state,
            "officetype": best.officetype,
        })

    results.sort(key=lambda x: x["pincode"])
    return results[:top_n]
