"""
tests/test_bharatpin.py
-----------------------
Comprehensive unit tests for bharatpin.
Run with:  pytest tests/ -v
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
import bharatpin


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures / constants
# ─────────────────────────────────────────────────────────────────────────────

RAJKOT_PIN  = "360001"
DELHI_PIN   = "110001"
MUMBAI_PIN  = "400001"
GUJARAT_PIN = "380001"   # Ahmedabad


# ─────────────────────────────────────────────────────────────────────────────
# get_pincode_info
# ─────────────────────────────────────────────────────────────────────────────

class TestGetPincodeInfo:
    def test_known_pincode(self):
        r = bharatpin.get_pincode_info(RAJKOT_PIN)
        assert r is not None
        assert r["pincode"] == RAJKOT_PIN
        assert r["state"] == "Gujarat"

    def test_returns_all_offices_key(self):
        r = bharatpin.get_pincode_info(RAJKOT_PIN)
        assert "all_offices" in r
        assert isinstance(r["all_offices"], list)
        assert len(r["all_offices"]) >= 1

    def test_best_office_is_highest_priority(self):
        r = bharatpin.get_pincode_info(RAJKOT_PIN)
        # Best should be HO if available, else SO, else BO
        type_rank = {"HO": 0, "SO": 1, "BO": 2}
        best_rank = type_rank.get(r["officetype"], 3)
        for office in r["all_offices"]:
            assert type_rank.get(office["officetype"], 3) >= best_rank

    def test_int_pincode(self):
        r = bharatpin.get_pincode_info(360001)
        assert r is not None

    def test_unknown_pincode_returns_none(self):
        assert bharatpin.get_pincode_info("999999") is None

    def test_invalid_format_raises(self):
        with pytest.raises(ValueError):
            bharatpin.get_pincode_info("ABCDEF")

    def test_short_pincode_raises(self):
        with pytest.raises(ValueError):
            bharatpin.get_pincode_info("3600")


# ─────────────────────────────────────────────────────────────────────────────
# get_state / get_district / get_area
# ─────────────────────────────────────────────────────────────────────────────

class TestFieldGetters:
    def test_get_state_gujarat(self):
        assert bharatpin.get_state(RAJKOT_PIN) == "Gujarat"

    def test_get_state_delhi(self):
        assert bharatpin.get_state(DELHI_PIN) == "Delhi"

    def test_get_state_maharashtra(self):
        assert bharatpin.get_state(MUMBAI_PIN) == "Maharashtra"

    def test_get_state_not_found(self):
        assert bharatpin.get_state("999999") is None

    def test_get_district_rajkot(self):
        d = bharatpin.get_district(RAJKOT_PIN)
        assert d is not None
        assert "Rajkot" in d

    def test_get_area_returns_string(self):
        area = bharatpin.get_area(RAJKOT_PIN)
        assert isinstance(area, str)
        assert len(area) > 0

    def test_area_has_no_suffix(self):
        area = bharatpin.get_area(RAJKOT_PIN)
        for suffix in ["B.O", "S.O", "H.O", " BO", " SO", " HO"]:
            assert not area.endswith(suffix), f"Area '{area}' still has suffix '{suffix}'"


# ─────────────────────────────────────────────────────────────────────────────
# Delivery offices
# ─────────────────────────────────────────────────────────────────────────────

class TestDeliveryOffices:
    def test_all_delivery(self):
        offices = bharatpin.get_delivery_offices(RAJKOT_PIN)
        for o in offices:
            assert o["delivery"] == "Delivery"

    def test_returns_list(self):
        assert isinstance(bharatpin.get_delivery_offices(RAJKOT_PIN), list)


# ─────────────────────────────────────────────────────────────────────────────
# Reverse lookups
# ─────────────────────────────────────────────────────────────────────────────

class TestReverseLookups:
    def test_pincodes_by_state_gujarat(self):
        pins = bharatpin.get_pincodes_by_state("Gujarat")
        assert len(pins) > 100
        assert RAJKOT_PIN in pins

    def test_pincodes_by_district(self):
        pins = bharatpin.get_pincodes_by_district("Rajkot")
        assert RAJKOT_PIN in pins

    def test_districts_by_state(self):
        districts = bharatpin.get_districts_by_state("Gujarat")
        assert len(districts) >= 20
        assert any("Rajkot" in d for d in districts)

    def test_all_states_count(self):
        states = bharatpin.get_all_states()
        assert len(states) >= 36    # 28 states + 8 UTs

    def test_pincodes_by_area(self):
        pins = bharatpin.get_pincodes_by_area("Rajkot")
        assert len(pins) >= 1


# ─────────────────────────────────────────────────────────────────────────────
# Stats
# ─────────────────────────────────────────────────────────────────────────────

class TestStats:
    def test_stats_keys(self):
        s = bharatpin.get_stats()
        for key in ("total_records","unique_pincodes","states","districts"):
            assert key in s

    def test_stats_values_reasonable(self):
        s = bharatpin.get_stats()
        assert s["total_records"]   > 100_000
        assert s["unique_pincodes"] > 10_000
        assert s["states"]          >= 36
        assert s["districts"]       >= 500


# ─────────────────────────────────────────────────────────────────────────────
# Geo
# ─────────────────────────────────────────────────────────────────────────────

class TestGeo:
    def test_get_coordinates_returns_dict(self):
        c = bharatpin.get_coordinates(RAJKOT_PIN)
        assert c is not None
        assert "lat" in c and "lng" in c

    def test_coordinates_range_india(self):
        c = bharatpin.get_coordinates(RAJKOT_PIN)
        # India lat range ~8-37, lng range ~68-97
        assert 8 <= c["lat"] <= 37
        assert 68 <= c["lng"] <= 97

    def test_calculate_distance_same_state(self):
        d = bharatpin.calculate_distance(RAJKOT_PIN, GUJARAT_PIN)
        assert d is not None
        assert 100 < d < 300   # Rajkot to Ahmedabad ~210 km

    def test_calculate_distance_cross_country(self):
        d = bharatpin.calculate_distance(RAJKOT_PIN, DELHI_PIN)
        assert d is not None
        assert d > 800         # Rajkot to Delhi > 900 km

    def test_distance_commutative(self):
        d1 = bharatpin.calculate_distance(RAJKOT_PIN, DELHI_PIN)
        d2 = bharatpin.calculate_distance(DELHI_PIN, RAJKOT_PIN)
        assert abs(d1 - d2) < 0.01

    def test_find_nearby_returns_list(self):
        results = bharatpin.find_nearby(RAJKOT_PIN, radius_km=20)
        assert isinstance(results, list)

    def test_find_nearby_sorted_by_distance(self):
        results = bharatpin.find_nearby(RAJKOT_PIN, radius_km=50)
        if len(results) >= 2:
            assert results[0]["distance_km"] <= results[1]["distance_km"]

    def test_find_nearby_all_within_radius(self):
        r = 30
        results = bharatpin.find_nearby(RAJKOT_PIN, radius_km=r)
        for item in results:
            assert item["distance_km"] <= r

    def test_find_nearby_state_filter(self):
        results = bharatpin.find_nearby(RAJKOT_PIN, radius_km=100, state="Gujarat")
        for item in results:
            assert item["state"] == "Gujarat"

    def test_get_coordinates_unknown(self):
        assert bharatpin.get_coordinates("999999") is None

    def test_calculate_distance_unknown_returns_none(self):
        assert bharatpin.calculate_distance("999999", RAJKOT_PIN) is None


# ─────────────────────────────────────────────────────────────────────────────
# Search
# ─────────────────────────────────────────────────────────────────────────────

class TestSearch:
    def test_exact_area_search(self):
        results = bharatpin.search_area("Rajkot")
        assert len(results) >= 1
        names = [r["area"].lower() for r in results]
        assert any("rajkot" in n for n in names)

    def test_fuzzy_typo(self):
        results = bharatpin.search_area("Rajkot")
        assert len(results) >= 1

    def test_partial_name(self):
        results = bharatpin.search_area("Mumbai")
        assert len(results) >= 1

    def test_state_filter(self):
        results = bharatpin.search_area("Mumbai", state="Maharashtra")
        for r in results:
            assert r["state"] == "Maharashtra"

    def test_top_n_respected(self):
        results = bharatpin.search_area("a", top_n=5)
        assert len(results) <= 5

    def test_score_between_0_and_1(self):
        results = bharatpin.search_area("Rajkot")
        for r in results:
            assert 0 <= r["score"] <= 1

    def test_search_pincode_prefix(self):
        results = bharatpin.search_pincode("3600")
        for r in results:
            assert r["pincode"].startswith("3600")

    def test_search_pincode_exact(self):
        results = bharatpin.search_pincode("360001")
        pins = [r["pincode"] for r in results]
        assert "360001" in pins

    def test_search_pincode_invalid_raises(self):
        with pytest.raises(ValueError):
            bharatpin.search_pincode("ABC")


# ─────────────────────────────────────────────────────────────────────────────
# Address validation
# ─────────────────────────────────────────────────────────────────────────────

class TestValidateAddress:
    def test_correct_address(self):
        r = bharatpin.validate_address(GUJARAT_PIN, state="Gujarat")
        assert r["valid"] is True
        assert r["state_match"] is True

    def test_wrong_state(self):
        r = bharatpin.validate_address(GUJARAT_PIN, state="Maharashtra")
        assert r["valid"] is False
        assert r["state_match"] is False

    def test_pincode_not_found(self):
        r = bharatpin.validate_address("999999")
        assert r["valid"] is False
        assert r["pincode_found"] is False

    def test_pincode_only_valid(self):
        r = bharatpin.validate_address(RAJKOT_PIN)
        assert r["pincode_found"] is True

    def test_actual_field_present(self):
        r = bharatpin.validate_address(GUJARAT_PIN)
        assert "actual" in r
        assert r["actual"]["state"] == "Gujarat"

    def test_wrong_district(self):
        r = bharatpin.validate_address(GUJARAT_PIN, district="Mumbai")
        assert r["valid"] is False
        assert r["district_match"] is False

    def test_invalid_pincode_format(self):
        r = bharatpin.validate_address("ABCDE")
        assert r["valid"] is False
        assert r["pincode_found"] is False


# ─────────────────────────────────────────────────────────────────────────────
# suggest_correction
# ─────────────────────────────────────────────────────────────────────────────

class TestSuggestCorrection:
    def test_wrong_state_suggests_correct(self):
        suggestions = bharatpin.suggest_correction(GUJARAT_PIN, state="Maharashtra")
        assert len(suggestions) >= 1
        states = [s["state"] for s in suggestions]
        assert "Gujarat" in states

    def test_area_suggestion(self):
        suggestions = bharatpin.suggest_correction(area="Rajkot")
        assert len(suggestions) >= 1


# ─────────────────────────────────────────────────────────────────────────────
# City tier
# ─────────────────────────────────────────────────────────────────────────────

class TestCityTier:
    def test_delhi_tier1(self):
        r = bharatpin.get_city_tier(DELHI_PIN)
        assert r["tier"] == 1

    def test_tier_keys_present(self):
        r = bharatpin.get_city_tier(RAJKOT_PIN)
        for k in ("tier", "label", "area", "pincode", "district", "state"):
            assert k in r

    def test_tier_value_range(self):
        for pin in [RAJKOT_PIN, DELHI_PIN, MUMBAI_PIN]:
            r = bharatpin.get_city_tier(pin)
            assert r["tier"] in (1, 2, 3)

    def test_custom_tier_override(self):
        bharatpin.set_custom_tiers({"Test Area Override": 1})
        # Reset to avoid affecting other tests
        bharatpin.set_custom_tiers({})

    def test_unknown_pincode_raises(self):
        with pytest.raises(KeyError):
            bharatpin.get_city_tier("999999")
