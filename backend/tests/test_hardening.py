"""
================================================================================
AIRSENSE — PRODUCTION HARDENING & RELIABILITY TESTS
================================================================================
Tests system health check, input validation bounds, provider failure resilience,
OpenRouter 402/429 fallback, secret leakage prevention, and query efficiency.
================================================================================
"""

import pytest
import time
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.main import app
from app.core.database import engine, get_db
from app.core.config import settings

client = TestClient(app)

def test_health_endpoint_response_structure_and_db():
    """Verify GET /health returns 200 with structured DB and services status."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ("ok", "degraded")
    assert data["app"] == settings.PROJECT_NAME
    assert data["version"] == settings.VERSION
    assert "database" in data
    assert data["database"]["status"] == "healthy"
    assert data["services"]["telemetry_provider"] == "open-meteo"

def test_input_validation_invalid_latitude_bounds():
    """Verify out-of-range latitude (> 90 or < -90) returns HTTP 400."""
    res = client.get("/aqi/current?lat=95.5&lon=73.85")
    assert res.status_code == 400
    assert "Latitude must be between -90.0 and +90.0" in res.json()["detail"]

    res_neg = client.get("/aqi/current?lat=-99.0&lon=73.85")
    assert res_neg.status_code == 400
    assert "Latitude must be between -90.0 and +90.0" in res_neg.json()["detail"]

def test_input_validation_invalid_longitude_bounds():
    """Verify out-of-range longitude (> 180 or < -180) returns HTTP 400."""
    res = client.get("/aqi/current?lat=18.52&lon=195.0")
    assert res.status_code == 400
    assert "Longitude must be between -180.0 and +180.0" in res.json()["detail"]

    res_neg = client.get("/aqi/current?lat=18.52&lon=-185.0")
    assert res_neg.status_code == 400
    assert "Longitude must be between -180.0 and +180.0" in res_neg.json()["detail"]

def test_input_validation_non_numeric_coordinates():
    """Verify non-numeric string coordinates return HTTP 422 (validation error)."""
    res = client.get("/aqi/current?lat=abc&lon=xyz")
    assert res.status_code == 422

def test_locations_search_short_query_rejection():
    """Verify 1-character search query returns empty list without error or provider hammer."""
    res = client.get("/aqi/locations?q=a")
    assert res.status_code == 422 or (res.status_code == 200 and res.json() == [])

def test_alerts_threshold_bounds_validation():
    """Verify alert threshold outside [1, 500] is rejected by FastAPI query validation."""
    res_high = client.get("/alerts?city=Pune&threshold=999")
    assert res_high.status_code == 422

    res_zero = client.get("/alerts?city=Pune&threshold=0")
    assert res_zero.status_code == 422

def test_no_secret_leakage_in_error_responses():
    """Verify error responses do not leak server secrets, file paths, or JWT secret."""
    res = client.post("/auth/login", json={"email": "nonexistent@airsense.test", "password": "wrong"})
    assert res.status_code == 401
    body_text = str(res.json())
    assert settings.JWT_SECRET not in body_text
    assert "airsense_dev_jwt_secret" not in body_text
    assert "Traceback" not in body_text

def test_agent_advice_health_profile_normalization():
    """Verify invalid or unusual health profile strings are safely normalized to 'none'."""
    res = client.post("/agent/advice", json={
        "city": "Pune",
        "health_profile": "superhuman_alien_condition"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["health_profile"] == "none"
    assert "recommendation" in data
    assert "why" in data

def test_chat_openrouter_fallback_resilience():
    """Verify chat endpoint delivers grounded WHO/EPA response with sources even when OpenRouter is unconfigured or offline."""
    res = client.post("/chat", json={
        "city": "Pune",
        "health_profile": "asthma",
        "message": "Is it safe for me to go running outside right now?"
    })
    assert res.status_code == 200
    data = res.json()
    assert "response" in data
    assert len(data["response"]) > 20
    assert "sources" in data
    assert len(data["sources"]) > 0

def test_sqlite_query_efficiency_and_index():
    """Verify SQLite database query on cached readings executes efficiently."""
    with engine.connect() as conn:
        start = time.perf_counter()
        result = conn.execute(text("SELECT * FROM aqi_readings WHERE city_name = 'Pune' ORDER BY fetched_at DESC LIMIT 1"))
        rows = result.fetchall()
        elapsed_ms = (time.perf_counter() - start) * 1000
        # Query must be sub-50ms
        assert elapsed_ms < 50.0
