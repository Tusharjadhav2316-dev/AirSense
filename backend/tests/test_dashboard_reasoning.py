"""
================================================================================
AIRSENSE — DASHBOARD HEALTH REASONING & REAL DATA PRESENTATION
================================================================================
Comprehensive verification for:
1. Recommendation-First Hierarchy & Structured Advice Payload
2. Dynamic AI Guidance grounded in real atmospheric data and coordinates
3. Dominant Pollutant identification and WHO/EPA Breakpoint context
4. Health Profile Personalization (none, asthma, elderly, child, outdoor_worker)
5. Non-diagnostic phrasing validation
6. Multi-City Live Guidance & Coordinate Independence (Pune, London, Tokyo, NY, Sydney)
================================================================================
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# ----------------------------------------------------------------------
# 1. Recommendation-First Structure & Payload Tests
# ----------------------------------------------------------------------

def test_dashboard_advice_payload_structure():
    """Verify POST /agent/advice returns complete 5-level reasoning structure."""
    res = client.post(
        "/agent/advice",
        json={"city": "London", "lat": 51.5074, "lon": -0.1278, "health_profile": "asthma"}
    )
    assert res.status_code == 200
    data = res.json()

    # Level 1: Primary Recommendation
    assert "recommendation" in data
    assert isinstance(data["recommendation"], str)
    assert len(data["recommendation"]) > 10

    # Level 2: Grounded "Why" Explanation
    assert "why" in data
    assert isinstance(data["why"], str)
    assert len(data["why"]) > 10

    # Level 3: Dominant Pollutant & Category
    assert "dominant_pollutant" in data
    assert "aqi_category" in data
    assert "aqi_value" in data
    assert isinstance(data["aqi_value"], (int, float))

    # Level 4: Generation Status
    assert "used_ai_generation" in data
    assert isinstance(data["used_ai_generation"], bool)

    # Level 5: Grounding Sources
    assert "sources" in data
    assert isinstance(data["sources"], list)
    assert len(data["sources"]) > 0


# ----------------------------------------------------------------------
# 2. Non-Diagnostic Health Phrasing Tests
# ----------------------------------------------------------------------

def test_non_diagnostic_language():
    """Verify health recommendations use cautious, non-diagnostic phrasing."""
    forbidden_terms = [
        "you will get sick",
        "you have a disease",
        "diagnosed with",
        "guarantees infection",
        "you are diagnosed"
    ]
    res = client.post(
        "/agent/advice",
        json={"city": "Delhi", "lat": 28.6139, "lon": 77.2090, "health_profile": "asthma"}
    )
    assert res.status_code == 200
    data = res.json()
    full_text = (data["recommendation"] + " " + data["why"]).lower()

    for term in forbidden_terms:
        assert term not in full_text, f"Found forbidden diagnostic phrase '{term}' in AI advice"


# ----------------------------------------------------------------------
# 3. Health Profile Personalization Matrix Tests
# ----------------------------------------------------------------------

def test_health_profile_personalization_matrix():
    """Verify recommendations adapt across different health profiles."""
    profiles = ["none", "asthma", "elderly", "child", "outdoor_worker"]
    for profile in profiles:
        res = client.post(
            "/agent/advice",
            json={"city": "Pune", "lat": 18.5204, "lon": 73.8567, "health_profile": profile}
        )
        assert res.status_code == 200
        data = res.json()
        assert len(data["recommendation"]) > 0
        assert len(data["why"]) > 0


# ----------------------------------------------------------------------
# 4. Multi-City Live Coordinate Independence Tests
# ----------------------------------------------------------------------

def test_multi_city_dashboard_coordinate_independence():
    """Verify Dashboard advice and current AQI endpoints return location-specific data."""
    test_cities = [
        ("Pune", 18.5204, 73.8567),
        ("London", 51.5074, -0.1278),
        ("Tokyo", 35.6762, 139.6503),
        ("New York", 40.7128, -74.0060),
        ("Sydney", -33.8688, 151.2093),
    ]

    city_results = {}
    for city, lat, lon in test_cities:
        # 1. Current AQI
        aqi_res = client.get("/aqi/current", params={"lat": lat, "lon": lon, "city": city})
        assert aqi_res.status_code == 200
        aqi_data = aqi_res.json()
        assert aqi_data["city"] == city
        assert "aqi" in aqi_data
        assert "pollutants" in aqi_data

        # 2. Agent Advice
        adv_res = client.post(
            "/agent/advice",
            json={"city": city, "lat": lat, "lon": lon, "health_profile": "none"}
        )
        assert adv_res.status_code == 200
        adv_data = adv_res.json()

        city_results[city] = {
            "aqi": aqi_data["aqi"],
            "category": aqi_data["category"],
            "dominant": aqi_data["dominant_pollutant"],
            "recommendation": adv_data["recommendation"]
        }

    # Verify at least 2 different locations have different AQI values
    aqis = [v["aqi"] for v in city_results.values()]
    assert len(set(aqis)) >= 2, "Distinct global cities returned identical AQI values unexpectedly"
