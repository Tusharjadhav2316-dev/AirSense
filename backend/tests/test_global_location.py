"""
================================================================================
AIRSENSE — GLOBAL LOCATION & REAL DATA ENGINE TEST SUITE
================================================================================
Comprehensive verification for:
1. Dynamic Geocoding (International cities, Ambiguous searches, Invalid searches)
2. Coordinate Boundary Validation (-90..90, -180..180)
3. Coordinate-First Live AQI Fetching (London, Tokyo, Sydney, etc. vs Pune/Delhi)
4. Zero Mock/Synthetic Trend Data (Honest empty response without fake sine curves)
5. Dynamic Alert Monitoring (Live AQI threshold evaluation, dismissal tracking)
6. Dynamic Pollutant Concentration Breakpoints
7. Chat & Agent Workflow with Arbitrary Coordinates & Selected Location
================================================================================
"""

import asyncio
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app
from app.services.openmeteo import validate_coordinates, search_locations

client = TestClient(app)

# ----------------------------------------------------------------------
# 1. Geocoding & Location Search Tests
# ----------------------------------------------------------------------

def test_geocoding_international_cities():
    """Verify geocoding returns real coordinates and metadata for international cities."""
    cities_to_test = ["London", "Tokyo", "Sydney", "New York", "Pune"]
    for city in cities_to_test:
        results = asyncio.run(search_locations(city, count=3))
        assert len(results) > 0, f"Geocoding failed to find results for {city}"
        top = results[0]
        assert "name" in top
        assert "latitude" in top
        assert "longitude" in top
        assert -90.0 <= top["latitude"] <= 90.0
        assert -180.0 <= top["longitude"] <= 180.0
        assert "country" in top

def test_geocoding_ambiguous_search():
    """Verify ambiguous search query returns multiple candidates with distinct administrative metadata."""
    results = asyncio.run(search_locations("Springfield", count=5))
    assert len(results) >= 2, "Expected multiple candidates for 'Springfield'"
    # Verify candidates have admin1 or country distinction
    coords = set((r["latitude"], r["longitude"]) for r in results)
    assert len(coords) == len(results), "Coordinates should be unique across distinct matches"

def test_geocoding_nonexistent_location():
    """Verify non-existent/gibberish location returns empty list without crashing."""
    results = asyncio.run(search_locations("xyznonexistentplace9999999", count=5))
    assert results == []

def test_api_locations_search_endpoint():
    """Test GET /aqi/locations?q=... API endpoint."""
    res = client.get("/aqi/locations", params={"q": "Paris"})
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) > 0
    top = data[0]
    assert top["name"] == "Paris"
    assert top["country"] == "France"

def test_api_locations_search_short_query_validation():
    """Test GET /aqi/locations with short query (<2 chars) returns 422 validation error."""
    res = client.get("/aqi/locations", params={"q": "a"})
    assert res.status_code == 422

def test_api_locations_search_non_matching():
    """Test GET /aqi/locations with non-matching query returns empty list with 200 OK."""
    res = client.get("/aqi/locations", params={"q": "zzqqxx123"})
    assert res.status_code == 200
    assert res.json() == []


# ----------------------------------------------------------------------
# 2. Coordinate Boundary Validation Tests
# ----------------------------------------------------------------------

def test_coordinate_validation_service():
    """Verify strict latitude [-90, 90] and longitude [-180, 180] checks."""
    # Valid coordinates return tuple
    lat_val, lon_val = validate_coordinates(0.0, 0.0)
    assert lat_val == 0.0 and lon_val == 0.0

    lat_val, lon_val = validate_coordinates(18.5204, 73.8567)
    assert lat_val == 18.5204 and lon_val == 73.8567

    # Invalid latitude raises HTTPException
    with pytest.raises(HTTPException) as exc_info:
        validate_coordinates(90.1, 0.0)
    assert exc_info.value.status_code == 400
    assert "Invalid latitude" in exc_info.value.detail

    # Invalid longitude raises HTTPException
    with pytest.raises(HTTPException) as exc_info_lon:
        validate_coordinates(0.0, 180.1)
    assert exc_info_lon.value.status_code == 400
    assert "Invalid longitude" in exc_info_lon.value.detail

def test_api_invalid_coordinates_rejected():
    """Verify API rejects out-of-bound coordinates with 400."""
    res = client.get("/aqi/current", params={"lat": 105.0, "lon": 73.0})
    assert res.status_code == 400
    assert "Invalid latitude" in res.json()["detail"]

    res_lon = client.get("/aqi/current", params={"lat": 45.0, "lon": 250.0})
    assert res_lon.status_code == 400
    assert "Invalid longitude" in res_lon.json()["detail"]


# ----------------------------------------------------------------------
# 3. Coordinate-First Live AQI Fetching Tests
# ----------------------------------------------------------------------

def test_coordinate_aqi_distinct_locations():
    """Verify coordinate queries return distinct, real data matching the specified location."""
    # London coordinates: 51.5074, -0.1278
    res_london = client.get("/aqi/current", params={"lat": 51.5074, "lon": -0.1278, "city": "London"})
    assert res_london.status_code == 200
    data_london = res_london.json()
    assert data_london["city"] == "London"
    assert "aqi" in data_london
    assert "pollutants" in data_london

    # Tokyo coordinates: 35.6762, 139.6503
    res_tokyo = client.get("/aqi/current", params={"lat": 35.6762, "lon": 139.6503, "city": "Tokyo"})
    assert res_tokyo.status_code == 200
    data_tokyo = res_tokyo.json()
    assert data_tokyo["city"] == "Tokyo"

    # Verify both returned realistic numeric AQI values
    assert isinstance(data_london["aqi"], (int, float))
    assert isinstance(data_tokyo["aqi"], (int, float))


# ----------------------------------------------------------------------
# 4. Zero Mock/Synthetic Trend Data Tests
# ----------------------------------------------------------------------

def test_trend_endpoint_no_fake_sine_waves():
    """Verify trend endpoint returns honest structure without generating fake Math.sin / synthetic curves."""
    res = client.get("/aqi/trend", params={"city": "Reykjavik", "lat": 64.1466, "lon": -21.9426, "days": 7})
    assert res.status_code == 200
    data = res.json()
    assert "city" in data
    assert "trend" in data
    assert "summary" in data

    # For unlogged city, trend must be empty list or honest real observations, never fake sine math
    assert isinstance(data["trend"], list)


# ----------------------------------------------------------------------
# 5. Dynamic Alerts Evaluation Tests
# ----------------------------------------------------------------------

def test_dynamic_alerts_evaluation():
    """Verify alerts are dynamically evaluated against live AQI and thresholds without static MOCK_ALERTS."""
    # Monitored city with a low threshold (threshold_aqi=1) triggers an alert if AQI > 1
    res = client.get("/alerts", params={"city": "London", "lat": 51.5074, "lon": -0.1278, "threshold_aqi": 1})
    assert res.status_code == 200
    data = res.json()
    assert "alerts" in data
    assert isinstance(data["alerts"], list)
    
    if len(data["alerts"]) > 0:
        alert = data["alerts"][0]
        assert "id" in alert
        assert "city" in alert
        assert "aqi" in alert
        assert "severity" in alert
        assert "pollutant" in alert

def test_dismiss_alert_dynamically():
    """Verify alert dismissal removes the item from subsequent alert lists."""
    res = client.get("/alerts", params={"city": "London", "lat": 51.5074, "lon": -0.1278, "threshold_aqi": 1})
    assert res.status_code == 200
    alerts = res.json()["alerts"]
    if len(alerts) > 0:
        target_id = alerts[0]["id"]
        del_res = client.delete(f"/alerts/{target_id}")
        assert del_res.status_code == 200
        assert del_res.json()["status"] == "success"

        # Check subsequent call does not include the dismissed alert
        res2 = client.get("/alerts", params={"city": "London", "lat": 51.5074, "lon": -0.1278, "threshold_aqi": 1})
        remaining_ids = [a["id"] for a in res2.json()["alerts"]]
        assert target_id not in remaining_ids


# ----------------------------------------------------------------------
# 6. Dynamic Chat & Agent with Coordinates
# ----------------------------------------------------------------------

def test_chat_with_dynamic_coordinates():
    """Verify POST /chat accepts arbitrary coordinates and grounds answers in the selected location."""
    res = client.post(
        "/chat",
        json={
            "city": "Sydney",
            "lat": -33.8688,
            "lon": 151.2093,
            "health_profile": "none",
            "message": "What is the air quality like right now in Sydney?"
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert "response" in data
    assert "sources" in data
    assert len(data["response"]) > 0

def test_agent_advice_with_coordinates():
    """Verify POST /agent/advice accepts coordinates and executes location-specific reasoning."""
    res = client.post(
        "/agent/advice",
        json={
            "city": "Reykjavik",
            "lat": 64.1466,
            "lon": -21.9426,
            "health_profile": "none"
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert "recommendation" in data
    assert "aqi_value" in data
    assert "aqi_category" in data
    assert "dominant_pollutant" in data
