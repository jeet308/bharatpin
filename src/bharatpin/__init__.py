"""
bharatpin
=========
India-first PIN code intelligence library.
165,627 records · 19,586 pincodes · 37 states/UTs · Zero dependencies.
"""

from __future__ import annotations

__version__     = "1.0.0"
__author__      = "bharatpin contributors"
__description__ = "India-first PIN code intelligence library — zero dependencies"

from bharatpin.core import (
    get_pincode_info,
    get_state,
    get_district,
    get_area,
    get_all_areas,
    get_all_offices_info,
    get_offices,
    get_delivery_offices,
    get_pincodes_by_area,
    get_pincodes_by_district,
    get_pincodes_by_state,
    get_districts_by_state,
    get_all_states,
    get_all_districts,
    get_stats,
)
from bharatpin.search  import search_area, search_pincode
from bharatpin.geo     import find_nearby, calculate_distance, get_coordinates
from bharatpin.address import validate_address, suggest_correction
from bharatpin.tier    import get_city_tier, set_custom_tiers

__all__ = [
    "get_pincode_info", "get_state", "get_district", "get_area",
    "get_all_areas", "get_all_offices_info",
    "get_offices", "get_delivery_offices",
    "get_pincodes_by_area", "get_pincodes_by_district", "get_pincodes_by_state",
    "get_districts_by_state", "get_all_states", "get_all_districts", "get_stats",
    "search_area", "search_pincode",
    "find_nearby", "calculate_distance", "get_coordinates",
    "validate_address", "suggest_correction",
    "get_city_tier", "set_custom_tiers",
]
